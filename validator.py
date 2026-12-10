"""Independent route and objective validation for CVRP solutions."""

from __future__ import annotations

import math
from dataclasses import dataclass

from model import CVRPInstance


def euclidean_edge_distance(a: tuple[float, float], b: tuple[float, float]) -> int:
    """TSPLIB EUC_2D edge length: round each Euclidean edge half up."""
    return math.floor(math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) + 0.5)


@dataclass(frozen=True)
class RouteMetrics:
    route: tuple[int, ...]
    load: int
    distance: int
    capacity_utilization: float


@dataclass(frozen=True)
class ValidationReport:
    feasible: bool
    total_distance: int
    route_metrics: tuple[RouteMetrics, ...]
    errors: tuple[str, ...]


def validate_solution(
    instance: CVRPInstance,
    routes: list[list[int]] | tuple[tuple[int, ...], ...],
    capacity: int | None = None,
) -> ValidationReport:
    """Check route shape, customer coverage, loads, and recomputed integer distance."""
    cap = instance.capacity if capacity is None else capacity
    errors: list[str] = []
    seen: list[int] = []
    metrics: list[RouteMetrics] = []
    total_distance = 0
    known = set(instance.node_ids)

    for route_no, raw_route in enumerate(routes, 1):
        route = tuple(raw_route)
        if len(route) < 3:
            errors.append(f"Route {route_no} is empty or does not contain a customer.")
            continue
        if route[0] != instance.depot or route[-1] != instance.depot:
            errors.append(f"Route {route_no} must start and end at depot {instance.depot}.")
        customer_nodes = list(route[1:-1])
        if any(node == instance.depot for node in customer_nodes):
            errors.append(f"Route {route_no} contains the depot between its endpoints.")
        for node in customer_nodes:
            if node not in known:
                errors.append(f"Route {route_no} contains unknown node ID {node}.")
            elif node != instance.depot:
                seen.append(node)
        load = sum(instance.demands[node] for node in customer_nodes if node in instance.demands)
        if load > cap:
            errors.append(f"Route {route_no} load {load} exceeds capacity {cap}.")
        route_distance = 0
        for left, right in zip(route, route[1:]):
            if left in instance.coordinates and right in instance.coordinates:
                route_distance += euclidean_edge_distance(
                    instance.coordinates[left], instance.coordinates[right]
                )
        total_distance += route_distance
        metrics.append(
            RouteMetrics(
                route=route,
                load=load,
                distance=route_distance,
                capacity_utilization=load / cap if cap > 0 else 0.0,
            )
        )

    duplicates = sorted(node for node in set(seen) if seen.count(node) > 1)
    missing = sorted(set(instance.customers) - set(seen))
    extras = sorted(set(seen) - set(instance.customers))
    if duplicates:
        errors.append(f"Customers visited more than once: {duplicates[:10]}.")
    if missing:
        errors.append(f"Customers omitted: {missing[:10]}.")
    if extras:
        errors.append(f"Non-customer node IDs used as visits: {extras[:10]}.")
    return ValidationReport(not errors, total_distance, tuple(metrics), tuple(errors))
