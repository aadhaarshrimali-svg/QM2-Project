"""A self-contained Clarke-Wright and local-search CVRP heuristic."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

from model import CVRPInstance
from validator import euclidean_edge_distance


@dataclass(frozen=True)
class SolveResult:
    routes: tuple[tuple[int, ...], ...]
    total_distance: int
    elapsed_seconds: float
    best_found_seconds: float
    seed: int
    capacity: int


class InfeasibleInstanceError(ValueError):
    """Raised when no route can carry an individual customer demand."""


def solve_cvrp(
    instance: CVRPInstance,
    *,
    time_limit: float = 30.0,
    seed: int = 42,
    capacity: int | None = None,
) -> SolveResult:
    """Solve a single-depot CVRP within a hard maximum of 30 elapsed seconds.

    The default benchmark uses the input capacity, unrestricted homogeneous fleet,
    integer EUC_2D objective, and seed 42. A capacity override is intended only
    for a separately labeled operating scenario.
    """
    cap = instance.capacity if capacity is None else int(capacity)
    if cap <= 0:
        raise ValueError("Vehicle capacity must be positive.")
    if any(instance.demands[node] > cap for node in instance.customers):
        raise InfeasibleInstanceError("A customer demand exceeds the selected vehicle capacity.")
    limit = min(30.0, max(0.05, float(time_limit)))
    started = time.monotonic()
    deadline = started + limit
    rng = random.Random(seed)
    node_ids = instance.node_ids
    n = len(node_ids)
    depot_idx = node_ids.index(instance.depot)
    # Parser normalizes the depot to index zero, but retain correct indexing if
    # an instance is constructed directly by an importing caller.
    if depot_idx != 0:
        node_ids = (instance.depot, *(node for node in node_ids if node != instance.depot))
    index_for_id = {node_id: idx for idx, node_id in enumerate(node_ids)}
    demands = [instance.demands[node] for node in node_ids]
    m = len(node_ids)

    distances = [[0] * m for _ in range(m)]
    for i in range(m):
        a = instance.coordinates[node_ids[i]]
        for j in range(i + 1, m):
            value = euclidean_edge_distance(a, instance.coordinates[node_ids[j]])
            distances[i][j] = value
            distances[j][i] = value
        if (i & 15) == 15 and time.monotonic() >= deadline:
            raise TimeoutError("Optimization deadline reached while constructing the distance matrix.")

    customer_indices = [index_for_id[node] for node in instance.customers]
    depot_idx = index_for_id[instance.depot]

    def route_distance(route: list[int]) -> int:
        return sum(distances[u][v] for u, v in zip(route, route[1:]))

    def total_distance(routes: list[list[int]]) -> int:
        return sum(route_distance(route) for route in routes)

    # Feasible first-fit solution gives the search a valid incumbent immediately.
    incumbent: list[list[int]] = []
    current = [depot_idx]
    load = 0
    for customer in customer_indices:
        demand = demands[customer]
        if load + demand > cap and len(current) > 1:
            current.append(depot_idx)
            incumbent.append(current)
            current = [depot_idx]
            load = 0
        current.append(customer)
        load += demand
    if len(current) > 1:
        current.append(depot_idx)
        incumbent.append(current)

    best_routes = [route[:] for route in incumbent]
    best_distance = total_distance(best_routes)
    best_found = time.monotonic() - started

    def consider(routes: list[list[int]]) -> None:
        nonlocal best_routes, best_distance, best_found
        distance = total_distance(routes)
        if distance < best_distance:
            best_distance = distance
            best_routes = [route[:] for route in routes]
            best_found = time.monotonic() - started

    # Parallel Clarke-Wright savings. Random tie ordering makes seed 42 an
    # explicit, reproducible benchmark setting while leaving savings primary.
    savings: list[tuple[int, float, int, int]] = []
    complete_savings = True
    for offset, i in enumerate(customer_indices):
        for j in customer_indices[offset + 1 :]:
            saving = distances[depot_idx][i] + distances[depot_idx][j] - distances[i][j]
            savings.append((-saving, rng.random(), i, j))
        if (offset & 15) == 15 and time.monotonic() >= deadline:
            complete_savings = False
            break

    working_routes = [route[:] for route in incumbent]
    if complete_savings and time.monotonic() < deadline:
        savings.sort()
        route_by_id: dict[int, list[int]] = {customer: [customer] for customer in customer_indices}
        owner = list(range(m))
        next_route_id = m
        for position, (_, _, i, j) in enumerate(savings):
            if position % 512 == 0 and time.monotonic() >= deadline:
                break
            ri, rj = owner[i], owner[j]
            if ri == rj or ri not in route_by_id or rj not in route_by_id:
                continue
            left, right = route_by_id[ri], route_by_id[rj]
            if i not in (left[0], left[-1]) or j not in (right[0], right[-1]):
                continue
            if sum(demands[node] for node in left) + sum(demands[node] for node in right) > cap:
                continue
            if left[0] == i:
                left.reverse()
            if right[-1] == j:
                right.reverse()
            joined = left + right
            del route_by_id[ri]
            del route_by_id[rj]
            route_by_id[next_route_id] = joined
            for node in joined:
                owner[node] = next_route_id
            next_route_id += 1

        if time.monotonic() < deadline:
            working_routes = [[depot_idx, *route, depot_idx] for route in route_by_id.values()]
            consider(working_routes)

    route_loads = [sum(demands[node] for node in route[1:-1]) for route in working_routes]

    # Intra-route 2-opt descent.
    for route_no, route in enumerate(working_routes):
        while time.monotonic() < deadline:
            best_delta = 0
            best_pair: tuple[int, int] | None = None
            for i in range(1, len(route) - 2):
                a, b = route[i - 1], route[i]
                for k in range(i + 1, len(route) - 1):
                    c, d = route[k], route[k + 1]
                    delta = distances[a][c] + distances[b][d] - distances[a][b] - distances[c][d]
                    if delta < best_delta:
                        best_delta = delta
                        best_pair = (i, k)
                if (i & 15) == 0 and time.monotonic() >= deadline:
                    break
            if best_pair is None or time.monotonic() >= deadline:
                break
            i, k = best_pair
            route[i : k + 1] = reversed(route[i : k + 1])
            consider(working_routes)
        if time.monotonic() >= deadline:
            break

    # Best-improvement inter-route relocate and swap neighborhoods.
    rounds = 0
    while time.monotonic() < deadline:
        rounds += 1
        best_delta = 0
        move: tuple[str, int, int, int, int] | None = None
        checks = 0
        for ra, source in enumerate(working_routes):
            for ia in range(1, len(source) - 1):
                customer = source[ia]
                demand = demands[customer]
                prev_node, next_node = source[ia - 1], source[ia + 1]
                remove_delta = distances[prev_node][next_node] - distances[prev_node][customer] - distances[customer][next_node]
                for rb, target in enumerate(working_routes):
                    if ra == rb or route_loads[rb] + demand > cap:
                        continue
                    for edge in range(len(target) - 1):
                        left, right = target[edge], target[edge + 1]
                        delta = remove_delta + distances[left][customer] + distances[customer][right] - distances[left][right]
                        if delta < best_delta:
                            best_delta = delta
                            move = ("relocate", ra, ia, rb, edge)
                        checks += 1
                        if checks % 1024 == 0 and time.monotonic() >= deadline:
                            break
                    if checks % 1024 == 0 and time.monotonic() >= deadline:
                        break
                if checks % 1024 == 0 and time.monotonic() >= deadline:
                    break
            if time.monotonic() >= deadline:
                break

        if time.monotonic() < deadline:
            for ra in range(len(working_routes)):
                route_a = working_routes[ra]
                for rb in range(ra + 1, len(working_routes)):
                    route_b = working_routes[rb]
                    for ia in range(1, len(route_a) - 1):
                        node_a = route_a[ia]
                        for ib in range(1, len(route_b) - 1):
                            node_b = route_b[ib]
                            new_a = route_loads[ra] - demands[node_a] + demands[node_b]
                            new_b = route_loads[rb] - demands[node_b] + demands[node_a]
                            if new_a <= cap and new_b <= cap:
                                a0, a1 = route_a[ia - 1], route_a[ia + 1]
                                b0, b1 = route_b[ib - 1], route_b[ib + 1]
                                delta = (
                                    distances[a0][node_b] + distances[node_b][a1]
                                    - distances[a0][node_a] - distances[node_a][a1]
                                    + distances[b0][node_a] + distances[node_a][b1]
                                    - distances[b0][node_b] - distances[node_b][b1]
                                )
                                if delta < best_delta:
                                    best_delta = delta
                                    move = ("swap", ra, ia, rb, ib)
                            checks += 1
                            if checks % 1024 == 0 and time.monotonic() >= deadline:
                                break
                        if checks % 1024 == 0 and time.monotonic() >= deadline:
                            break
                    if time.monotonic() >= deadline:
                        break
                if time.monotonic() >= deadline:
                    break

        if move is None or time.monotonic() >= deadline:
            break
        kind, ra, ia, rb, pos = move
        if kind == "relocate":
            source, target = working_routes[ra], working_routes[rb]
            node = source.pop(ia)
            target.insert(pos + 1, node)
            route_loads[ra] -= demands[node]
            route_loads[rb] += demands[node]
            if len(source) == 2:
                del working_routes[ra]
                del route_loads[ra]
        else:
            route_a, route_b = working_routes[ra], working_routes[rb]
            node_a, node_b = route_a[ia], route_b[pos]
            route_a[ia], route_b[pos] = node_b, node_a
            route_loads[ra] += demands[node_b] - demands[node_a]
            route_loads[rb] += demands[node_a] - demands[node_b]
        consider(working_routes)
        if rounds > len(customer_indices) * 3:
            break

    result_routes = tuple(tuple(node_ids[index] for index in route) for route in best_routes)
    elapsed = time.monotonic() - started
    return SolveResult(
        routes=result_routes,
        total_distance=best_distance,
        elapsed_seconds=elapsed,
        best_found_seconds=best_found,
        seed=seed,
        capacity=cap,
    )
