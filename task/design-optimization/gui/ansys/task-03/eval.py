#!/usr/bin/env python3
import read_only_eval


def require_beam_mesh(by_node, grid):
    """Match each 25 mm station and each adjoining BEAM188 segment, independent of numbering."""
    ordered = sorted(by_node, key=lambda node: by_node[node][0])
    if len(ordered) != 21 or grid.n_cells != 20:
        raise read_only_eval.InvalidArtifact("beam divisions")
    for station, node in enumerate(ordered):
        expected = (25.0 * station, 0.0, 0.0)
        if not all(read_only_eval.close(x, target, 1.0e-5) for x, target in zip(by_node[node], expected)):
            raise read_only_eval.InvalidArtifact("beam axis or equal divisions")
    node_ids = grid.point_data["ansys_node_num"]
    segments = set()
    for index in range(grid.n_cells):
        cell = grid.GetCell(index)
        if cell.GetNumberOfPoints() != 2:
            raise read_only_eval.InvalidArtifact("beam line element")
        segments.add(frozenset(int(node_ids[cell.GetPointId(i)]) for i in range(2)))
    if segments != {frozenset(pair) for pair in zip(ordered, ordered[1:])}:
        raise read_only_eval.InvalidArtifact("beam connectivity")
    return ordered[0], ordered[-1]


def validate_beam(mapdl, common, constraints, forces, config):
    left, right = require_beam_mesh(common["mesh"][2], common["mesh"][3])
    fixed = {(node, dof) for node in (left, right) for dof in ("UX", "UY", "UZ", "ROTX", "ROTY", "ROTZ")}
    if constraints != fixed:
        raise read_only_eval.InvalidArtifact("fixed-fixed beam supports")
    metrics = read_only_eval.validate_beam_modal(mapdl, common, constraints, forces, config)
    result = mapdl.result
    require_beam_mesh(dict(zip(result.mesh.nnum, result.mesh.nodes)), result.grid)
    if result.nsets < 3:
        raise read_only_eval.InvalidArtifact("first three modal results required")
    return metrics


CONFIG = {
    "kind": "beam_modal",
    "direction": "maximize",
    "baseline_files": ["baseline_apdl_fixed_beam_modal.db", "baseline_apdl_fixed_beam_modal.rst"],
    "submission_files": ["submission.db", "submission.rst"],
    "result_suffix": ".rst",
    "port_seed": 56330,
    "section": {"outer": [6.0, 16.0], "area": [50.0, 160.0], "wall": [1.0, 4.0]},
}


if __name__ == "__main__":
    read_only_eval.VALIDATORS["beam_modal"] = validate_beam
    raise SystemExit(read_only_eval.main(CONFIG))
