"""Parser for standard single-depot TSPLIB CVRP .vrp files."""

from __future__ import annotations

from model import CVRPInstance


class VRPParseError(ValueError):
    """Raised when an input file is not a supported CVRP instance."""


def parse_vrp(data: bytes | str, filename: str = "uploaded.vrp") -> CVRPInstance:
    """Parse a CVRP file from bytes or text without writing it to disk."""
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise VRPParseError("The file must be UTF-8 text.") from exc
    else:
        text = data.lstrip("\ufeff")

    headers: dict[str, str] = {}
    coords: dict[int, tuple[float, float]] = {}
    demands: dict[int, int] = {}
    depots: list[int] = []
    section: str | None = None

    for line_no, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.upper() == "EOF":
            continue
        upper = line.upper()
        if upper in {"NODE_COORD_SECTION", "DEMAND_SECTION", "DEPOT_SECTION"}:
            section = upper
            continue

        if section == "NODE_COORD_SECTION":
            fields = line.split()
            if len(fields) < 3:
                raise VRPParseError(f"Line {line_no}: expected node ID and x/y coordinates.")
            try:
                node_id = int(fields[0])
                point = (float(fields[1]), float(fields[2]))
            except ValueError as exc:
                raise VRPParseError(f"Line {line_no}: invalid coordinate record.") from exc
            if node_id in coords:
                raise VRPParseError(f"Line {line_no}: duplicate coordinate for node {node_id}.")
            coords[node_id] = point
        elif section == "DEMAND_SECTION":
            fields = line.split()
            if len(fields) < 2:
                raise VRPParseError(f"Line {line_no}: expected node ID and demand.")
            try:
                node_id = int(fields[0])
                raw_demand = float(fields[1])
                demand = int(raw_demand)
            except ValueError as exc:
                raise VRPParseError(f"Line {line_no}: invalid demand record.") from exc
            if demand != raw_demand or demand < 0:
                raise VRPParseError(f"Line {line_no}: demands must be nonnegative integers.")
            if node_id in demands:
                raise VRPParseError(f"Line {line_no}: duplicate demand for node {node_id}.")
            demands[node_id] = demand
        elif section == "DEPOT_SECTION":
            try:
                depot_id = int(line.split()[0])
            except (ValueError, IndexError) as exc:
                raise VRPParseError(f"Line {line_no}: invalid depot record.") from exc
            if depot_id == -1:
                section = None
            else:
                depots.append(depot_id)
        else:
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().upper()] = value.strip()
            else:
                fields = line.split(maxsplit=1)
                if len(fields) == 2:
                    headers[fields[0].strip().upper()] = fields[1].strip()

    try:
        dimension = int(headers["DIMENSION"])
        capacity = int(headers["CAPACITY"])
    except (KeyError, ValueError) as exc:
        raise VRPParseError("The file must declare integer DIMENSION and CAPACITY values.") from exc

    problem_type = headers.get("TYPE", "CVRP").upper()
    if problem_type not in {"CVRP", "VEHICLE ROUTING"}:
        raise VRPParseError(f"Unsupported TYPE {problem_type!r}; expected CVRP.")
    edge_type = headers.get("EDGE_WEIGHT_TYPE", "EUC_2D").upper()
    if edge_type != "EUC_2D":
        raise VRPParseError(f"Unsupported EDGE_WEIGHT_TYPE {edge_type!r}; expected EUC_2D.")
    if dimension != len(coords):
        raise VRPParseError(f"DIMENSION is {dimension}, but {len(coords)} coordinates were read.")
    if set(coords) != set(demands):
        missing = sorted(set(coords) - set(demands))
        extra = sorted(set(demands) - set(coords))
        raise VRPParseError(f"Coordinate/demand node IDs differ (missing demands={missing[:5]}, extra demands={extra[:5]}).")
    if len(depots) != 1:
        raise VRPParseError("Exactly one depot must be declared in DEPOT_SECTION.")
    depot = depots[0]
    if depot not in coords:
        raise VRPParseError(f"Depot node {depot} has no coordinate record.")
    if demands[depot] != 0:
        raise VRPParseError("The depot demand must be zero.")
    if capacity <= 0:
        raise VRPParseError("CAPACITY must be a positive integer.")
    if any(demand > capacity for node_id, demand in demands.items() if node_id != depot):
        raise VRPParseError("At least one customer demand exceeds the declared vehicle capacity.")

    ids = (depot, *(node_id for node_id in coords if node_id != depot))
    name = headers.get("NAME", filename.rsplit("/", 1)[-1])
    return CVRPInstance(
        name=name,
        dimension=dimension,
        capacity=capacity,
        depot=depot,
        node_ids=tuple(ids),
        coordinates=coords,
        demands=demands,
    )
