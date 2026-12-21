#!/usr/bin/env python3
import read_only_eval


def require_beam_mesh(by_node, grid):
    """Match each 25 mm station and each adjoining BEAM188 segment, independent of numbering."""
    ordered = sorted(by_node, key=lambda node: by_node[node][1])
    if len(ordered) != 41 or grid.n_cells != 40:
        raise read_only_eval.InvalidArtifact("beam divisions")
    for station, node in enumerate(ordered):
        expected = (0.0, 25.0 * station, 0.0)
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
    pins = {(left, "UX"), (left, "UY"), (left, "UZ"), (right, "UX"), (right, "UZ")}
    spin = constraints - pins
    if not pins <= constraints or len(spin) > 1 or any(dof != "ROTY" for _, dof in spin):
        raise read_only_eval.InvalidArtifact("pinned ends and free bending rotations")
    if any(key != (right, "FY") and abs(value) > 1.0e-10 for key, value in forces.items()):
        raise read_only_eval.InvalidArtifact("single reference load")
    metrics = read_only_eval.validate_beam_buckling(mapdl, common, constraints, forces, config)
    result = mapdl.result
    require_beam_mesh(dict(zip(result.mesh.nnum, result.mesh.nodes)), result.grid)
    return metrics


CONFIG = {
    "kind": "beam_buckling",
    "direction": "maximize",
    "baseline_files": ["baseline_wb_buckling.db", "baseline_wb_buckling.rst"],
    "submission_files": ["submission.db", "submission.rst"],
    "result_suffix": ".rst",
    "port_seed": 56320,
    "section": {"outer": [8.0, 20.0], "area": [80.0, 160.0], "wall": [1.0, 4.0]},
}


if __name__ == "__main__":
    read_only_eval.VALIDATORS["beam_buckling"] = validate_beam
    raise SystemExit(read_only_eval.main(CONFIG))
