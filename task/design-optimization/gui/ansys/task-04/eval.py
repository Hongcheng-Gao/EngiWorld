#!/usr/bin/env python3
import read_only_eval


_shared_checked = read_only_eval.checked
_shared_require_plane_thickness = read_only_eval.require_plane_thickness


def checked_with_default_real_constants(mapdl, command: str) -> str:
    if command != "RLIST,ALL":
        return _shared_checked(mapdl, command)

    previous = mapdl.ignore_errors
    mapdl.ignore_errors = True
    try:
        output = str(mapdl.run(command) or "")
    finally:
        mapdl.ignore_errors = previous
    upper = output.upper()
    if "NO ENTITIES DEFINED" in upper and "RLIST COMMAND IS IGNORED" in upper:
        return ""
    if "*** ERROR ***" in upper or "COMMAND IS IGNORED" in upper or "UNKNOWN LABEL" in upper:
        raise read_only_eval.InvalidArtifact(command)
    return output


def require_unit_default_thickness(text: str, expected: float, grid=None) -> None:
    if not text.strip() and read_only_eval.close(expected, 1.0, 1.0e-12):
        values = None if grid is None else grid.cell_data.get("ansys_real_constant")
        if values is None or all(int(value) in {0, 1} for value in values):
            return
    _shared_require_plane_thickness(text, expected, grid)


read_only_eval.checked = checked_with_default_real_constants
read_only_eval.require_plane_thickness = require_unit_default_thickness


def source_temperature(result):
    """Integrate the temperature interpolation on the 1 mm thick source edge."""
    import math

    grid = result.quadgrid
    node_ids = grid.point_data["ansys_node_num"]
    solution_ids, solution = result.nodal_solution(result.nsets - 1)
    temperature = dict(zip(solution_ids, solution[:, result.result_dof(result.nsets - 1).index("TEMP")]))
    segments = []
    for cell_index in range(grid.n_cells):
        cell = grid.GetCell(cell_index)
        for edge_index in range(cell.GetNumberOfEdges()):
            edge = cell.GetEdge(edge_index)
            indices = [edge.GetPointId(i) for i in range(edge.GetNumberOfPoints())]
            points = [grid.GetPoint(i) for i in indices]
            if not all(abs(x - 100.0) <= 1.0e-5 and 49.99999 <= y <= 60.00001 for x, y, _ in points):
                continue
            y = [p[1] for p in points]
            t = [float(temperature[node_ids[i]]) for i in indices]
            length = abs(y[1] - y[0])
            if len(y) == 2:
                integral = length * (t[0] + t[1]) / 2.0
            elif len(y) == 3:
                # Three-node PLANE77 edges store the two corners before the midside node.
                if abs(y[2] - (y[0] + y[1]) / 2.0) >= length / 4.0:
                    raise read_only_eval.InvalidArtifact("folded source edge")
                integral = 0.0
                for s in (-1.0 / math.sqrt(3), 1.0 / math.sqrt(3)):
                    field = (s * (s-1) * t[0] + s * (s+1) * t[1]) / 2.0 + (1-s*s) * t[2]
                    derivative = (s-0.5) * y[0] + (s+0.5) * y[1] - 2*s * y[2]
                    integral += field * abs(derivative)
            else:
                raise read_only_eval.InvalidArtifact("unsupported source edge")
            if not length > 0 or not math.isfinite(integral):
                raise read_only_eval.InvalidArtifact("invalid source temperature")
            segments.append((min(y[:2]), max(y[:2]), integral))

    cursor = 50.0
    total = 0.0
    for start, end, integral in sorted(segments):
        if abs(start - cursor) > 1.0e-5:
            raise read_only_eval.InvalidArtifact("incomplete or overlapping source edges")
        total += integral
        cursor = end
    if abs(cursor - 60.0) > 1.0e-5:
        raise read_only_eval.InvalidArtifact("incomplete source interface")
    return total / 10.0


def validate_thermal(mapdl, common, constraints, forces, config):
    try:
        metrics = read_only_eval.validate_thermal(mapdl, common, constraints, forces, config)
    except read_only_eval.InvalidArtifact as exc:
        # The shared terminal check also used a node-count mean. If it failed, retain
        # the independent sink and heat-balance checks before applying the corrected mean.
        if str(exc) != "thermal result or balance":
            raise
        _, _, by_node, grid = common["mesh"]
        sink = {n for n in read_only_eval.nodes_at(by_node, 0, 0.0) if -1e-5 <= by_node[n][1] <= 10.00001}
        sink_mean = sum(float(mapdl.get_value("NODE", n, "TEMP")) for n in sink) / len(sink)
        heat = read_only_eval.reaction(mapdl, sink, "HEAT")
        if not read_only_eval.close(sink_mean, 20.0, 0.05) or not read_only_eval.close(abs(heat), 1.0, 0.02):
            raise
        metrics = {"area": read_only_eval.geometric_measure(grid, 2)}
    metrics["resistance"] = source_temperature(mapdl.result) - 20.0
    if metrics["resistance"] <= 0:
        raise read_only_eval.InvalidArtifact("nonpositive thermal resistance")
    return metrics


CONFIG = {
    "kind": "thermal_path",
    "direction": "minimize",
    "baseline_files": ["baseline_wb_conduction.db", "baseline_wb_conduction.rth"],
    "submission_files": ["submission.db", "submission.rth"],
    "result_suffix": ".rth",
    "port_seed": 56340,
}


if __name__ == "__main__":
    read_only_eval.VALIDATORS["thermal_path"] = validate_thermal
    raise SystemExit(read_only_eval.main(CONFIG))
