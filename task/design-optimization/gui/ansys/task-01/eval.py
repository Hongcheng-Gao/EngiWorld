#!/usr/bin/env python3
import read_only_eval


def require_plate_traction(by_node, forces):
    """Check the direction and spatial extent of each edge traction (10 MPa over 200 mm)."""
    import math

    edge_loads = {}
    for side, x in ((-1, 0.0), (1, 100.0)):
        edge_nodes = read_only_eval.nodes_at(by_node, 0, x)
        edge_loads[side] = {by_node[node][1]: 0.0 for node in edge_nodes}
    for (node, label), value in forces.items():
        if abs(value) <= 1.0e-10:
            continue
        x, y, _ = by_node[node]
        if abs(x) <= 1.0e-5:
            side = -1
        elif abs(x - 100.0) <= 1.0e-5:
            side = 1
        else:
            raise read_only_eval.InvalidArtifact("interior applied load")
        if label != "FX" or not math.isfinite(value):
            raise read_only_eval.InvalidArtifact("traction must act in global X")
        edge_loads[side][y] += value * side

    for loads in edge_loads.values():
        positions = sorted(loads)
        total = sum(loads.values())
        if len(positions) < 2 or not read_only_eval.close(total, 2000.0, 20.0):
            raise read_only_eval.InvalidArtifact("edge traction resultant")
        widths = read_only_eval.face_axis_weights(positions)
        length = sum(widths.values())
        gaps = [b - a for a, b in zip(positions, positions[1:])]
        actual = expected = 0.0
        for i, y in enumerate(positions[:-1]):
            actual += loads[y] / total
            expected += widths[y] / length
            # At a cut between nodes, equivalent nodal loads can be assigned on either
            # side by the adjacent linear or quadratic edge. Allow its physical extent.
            adjacent = (gaps[max(0, i-1)], gaps[min(i+1, len(gaps)-1)])
            local_width = min(5.25, gaps[i] + max(adjacent))
            if abs(actual - expected) > local_width / length + 1.0e-7:
                raise read_only_eval.InvalidArtifact("nonuniform tensile edge traction")


def validate_plate(mapdl, common, constraints, forces, config):
    loads = read_only_eval.plane_loads(
        common["plane_elements"], common["mesh"][2], common["surface_loads"], forces, "plate_mass"
    )
    require_plate_traction(common["mesh"][2], loads)
    return read_only_eval.validate_plate(mapdl, common, constraints, forces, config)


CONFIG = {
    "kind": "plate_mass",
    "direction": "minimize",
    "baseline_files": ["baseline_apdl_hole_plate.db", "baseline_apdl_hole_plate.rst"],
    "submission_files": ["submission.db", "submission.rst"],
    "result_suffix": ".rst",
    "port_seed": 56310,
}


if __name__ == "__main__":
    read_only_eval.VALIDATORS["plate_mass"] = validate_plate
    raise SystemExit(read_only_eval.main(CONFIG))
