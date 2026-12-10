"""Shared data structures for CVRP instances."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CVRPInstance:
    name: str
    dimension: int
    capacity: int
    depot: int
    node_ids: tuple[int, ...]
    coordinates: dict[int, tuple[float, float]]
    demands: dict[int, int]

    @property
    def customers(self) -> tuple[int, ...]:
        return tuple(node_id for node_id in self.node_ids if node_id != self.depot)
