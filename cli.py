"""Command-line and importable entry point for the benchmark solver."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from parser import parse_vrp
from solver import solve_cvrp
from validator import validate_solution


def run_file(
    path: str | Path,
    *,
    time_limit: float = 30.0,
    seed: int = 42,
    capacity: int | None = None,
) -> dict[str, Any]:
    """Parse a local instance, solve it, and independently validate the result."""
    source = Path(path)
    instance = parse_vrp(source.read_bytes(), filename=source.name)
    result = solve_cvrp(instance, time_limit=time_limit, seed=seed, capacity=capacity)
    report = validate_solution(instance, result.routes, capacity=result.capacity)
    return {
        "instance": instance.name,
        "mode": "benchmark" if capacity is None else "scenario",
        "capacity": result.capacity,
        "seed": result.seed,
        "routes": [list(route) for route in result.routes],
        "vehicles_used": len(result.routes),
        "total_distance": result.total_distance,
        "elapsed_seconds": result.elapsed_seconds,
        "best_feasible_found_seconds": result.best_found_seconds,
        "feasible": report.feasible,
        "validated_distance": report.total_distance,
        "validation_errors": list(report.errors),
        "route_details": [
            {
                "route": list(metrics.route),
                "load": metrics.load,
                "distance": metrics.distance,
                "capacity_utilization": metrics.capacity_utilization,
            }
            for metrics in report.route_metrics
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Solve and validate a classical EUC_2D CVRP instance.")
    parser.add_argument("instance", help="Path to a compatible standard .vrp file")
    parser.add_argument("--time-limit", type=float, default=30.0, help="Optimization time limit in seconds (maximum 30; default 30)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--capacity", type=int, help="Optional scenario capacity; omit for the benchmark default")
    parser.add_argument("--json", action="store_true", help="Print full routes and route metrics as JSON")
    args = parser.parse_args(argv)

    try:
        result = run_file(args.instance, time_limit=args.time_limit, seed=args.seed, capacity=args.capacity)
    except (OSError, ValueError, TimeoutError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Instance: {result['instance']} ({result['mode']} mode)")
        print(f"Feasible and independently validated: {result['feasible']}")
        print(f"Vehicles used: {result['vehicles_used']}")
        print(f"Total integer distance: {result['total_distance']}")
        print(f"Elapsed optimization time: {result['elapsed_seconds']:.3f} s")
        print(f"Best feasible solution found at: {result['best_feasible_found_seconds']:.3f} s")
        for index, route in enumerate(result["route_details"], 1):
            print(
                f"Route {index}: {' -> '.join(map(str, route['route']))}; "
                f"load {route['load']}/{result['capacity']}; distance {route['distance']}"
            )
        if not result["feasible"]:
            print("Validation errors: " + "; ".join(result["validation_errors"]), file=sys.stderr)
            return 1
    return 0 if result["feasible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
