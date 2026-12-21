from __future__ import annotations

import math
import os
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

OUTPUT_ROOT = Path(os.environ.get("EVAL_OUTPUT_ROOT", "/home/user/Desktop"))

SPEC = {'output': 'task-023_output.dxf',
 'checks': [{'kind': 'dxf_circle', 'center': [-22.0, 0.0], 'radius': 2.5},
            {'kind': 'dxf_circle', 'center': [22.0, 0.0], 'radius': 2.5},
            {'kind': 'dxf_rect', 'width': 60.0, 'height': 36.5, 'center': [0.0, 0.75], 'tol': 0.05}],
 'dxf_circle_count': 2,
 'dxf_polyline_count': 1}


def _parse_stl(path: Path):
    data = path.read_bytes()
    triangles = []
    if len(data) >= 84:
        count = struct.unpack("<I", data[80:84])[0]
        if 84 + count * 50 == len(data):
            for i in range(count):
                values = struct.unpack("<12fH", data[84 + i * 50:134 + i * 50])
                coords = values[3:12]
                triangles.append(tuple((coords[j], coords[j + 1], coords[j + 2]) for j in range(0, 9, 3)))
            return triangles
    vertices = []
    for raw in data.decode("utf-8", errors="ignore").splitlines():
        parts = raw.strip().split()
        if len(parts) == 4 and parts[0].lower() == "vertex":
            vertices.append(tuple(float(v) for v in parts[1:]))
            if len(vertices) == 3:
                triangles.append(tuple(vertices))
                vertices = []
    return triangles


def _parse_off(path: Path):
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip() and not line.startswith("#")]
    if not lines or lines[0] != "OFF":
        return []
    n_vertices, n_faces, _ = [int(v) for v in lines[1].split()[:3]]
    vertices = [tuple(float(v) for v in lines[2 + i].split()[:3]) for i in range(n_vertices)]
    triangles = []
    for line in lines[2 + n_vertices:2 + n_vertices + n_faces]:
        parts = [int(v) for v in line.split()]
        if parts[0] >= 3:
            ids = parts[1:1 + parts[0]]
            for i in range(1, len(ids) - 1):
                triangles.append((vertices[ids[0]], vertices[ids[i]], vertices[ids[i + 1]]))
    return triangles


def _parse_3mf(path: Path):
    with zipfile.ZipFile(path) as archive:
        model_name = next(name for name in archive.namelist() if name.lower().endswith(".model"))
        root = ET.fromstring(archive.read(model_name))
    vertices = []
    triangles = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "vertex":
            vertices.append((float(elem.attrib["x"]), float(elem.attrib["y"]), float(elem.attrib["z"])))
        elif tag == "triangle":
            triangles.append((vertices[int(elem.attrib["v1"])], vertices[int(elem.attrib["v2"])], vertices[int(elem.attrib["v3"])]))
    return triangles


def _mesh_triangles(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".stl":
        return _parse_stl(path)
    if suffix == ".off":
        return _parse_off(path)
    if suffix == ".3mf":
        return _parse_3mf(path)
    return []


class Mesh:
    def __init__(self, triangles):
        self.triangles = triangles
        seen = {}
        for tri in triangles:
            for point in tri:
                seen[(round(point[0], 3), round(point[1], 3), round(point[2], 3))] = point
        self.vertices = list(seen.values())
        if self.vertices:
            self.mins = [min(p[i] for p in self.vertices) for i in range(3)]
            self.maxs = [max(p[i] for p in self.vertices) for i in range(3)]
        else:
            self.mins = [0.0, 0.0, 0.0]
            self.maxs = [0.0, 0.0, 0.0]

    @property
    def extents(self):
        return [self.maxs[i] - self.mins[i] for i in range(3)]

    @property
    def center(self):
        return [(self.maxs[i] + self.mins[i]) / 2 for i in range(3)]


def _close(actual, expected, tol):
    return abs(float(actual) - float(expected)) <= tol


def _bbox_ok(mesh: Mesh, expected, tol):
    return all(_close(actual, want, tol) for actual, want in zip(mesh.extents, expected))


def _axis_components(point, axis):
    x, y, z = point
    if axis == "z":
        return x, y, z
    if axis == "y":
        return x, z, y
    if axis == "x":
        return y, z, x
    raise ValueError(axis)


def _angle_in_range(angle, start, end):
    if start is None:
        return True
    deg = math.degrees(angle)
    if deg < 0:
        deg += 360
    start = float(start) % 360
    end = float(end) % 360
    if start <= end:
        return start <= deg <= end
    return deg >= start or deg <= end


def _cylinder_points(mesh: Mesh, check):
    axis = check["axis"]
    center_a, center_b = check["center"]
    radius = float(check["radius"])
    tol = float(check.get("tol", max(0.35, radius * 0.18)))
    axial_range = check.get("axial_range")
    angle_range = check.get("angle_range")
    points = []
    for point in mesh.vertices:
        a, b, axial = _axis_components(point, axis)
        if axial_range and not (float(axial_range[0]) - 0.75 <= axial <= float(axial_range[1]) + 0.75):
            continue
        angle = math.atan2(b - center_b, a - center_a)
        if angle_range and not _angle_in_range(angle, angle_range[0], angle_range[1]):
            continue
        dist = math.hypot(a - center_a, b - center_b)
        if abs(dist - radius) <= tol:
            points.append((angle, axial))
    return points


def _has_cylinder(mesh: Mesh, check):
    points = _cylinder_points(mesh, check)
    if len(points) < int(check.get("min_points", 8)):
        return False
    bins = {int(((angle + math.pi) / (2 * math.pi)) * 72) % 72 for angle, _ in points}
    if len(bins) < int(check.get("bins", 10)):
        return False
    axials = [axis for _, axis in points]
    return max(axials) - min(axials) >= float(check.get("span", 0.0))


def _has_circle_at(mesh: Mesh, check):
    axis = check["axis"]
    center_a, center_b = check.get("center", [0.0, 0.0])
    radius = float(check["radius"])
    axial = float(check["axial"])
    tol = float(check.get("tol", 0.6))
    bins = set()
    for point in mesh.vertices:
        a, b, t = _axis_components(point, axis)
        if abs(t - axial) > float(check.get("axial_tol", 0.75)):
            continue
        dist = math.hypot(a - center_a, b - center_b)
        if abs(dist - radius) <= tol:
            angle = math.atan2(b - center_b, a - center_a)
            bins.add(int(((angle + math.pi) / (2 * math.pi)) * 72) % 72)
    return len(bins) >= int(check.get("bins", 10))


def _has_slot(mesh: Mesh, check):
    cx, cy = check["center"]
    length = float(check["length"])
    width = float(check["width"])
    span = float(check["span"])
    tol = float(check.get("tol", 0.8))
    pts = [p for p in mesh.vertices if abs(p[0] - cx) <= length / 2 + tol and abs(p[1] - cy) <= width / 2 + tol]
    if len(pts) < 8:
        return False
    if max(p[2] for p in pts) - min(p[2] for p in pts) < span:
        return False
    if max(p[0] for p in pts) - min(p[0] for p in pts) < length - 1.0:
        return False
    if max(p[1] for p in pts) - min(p[1] for p in pts) < width - 0.8:
        return False
    offset = (length - width) / 2
    left = {"axis": "z", "center": [cx - offset, cy], "radius": width / 2, "span": span, "bins": 4, "tol": 0.5}
    right = {"axis": "z", "center": [cx + offset, cy], "radius": width / 2, "span": span, "bins": 4, "tol": 0.5}
    return _has_cylinder(mesh, left) and _has_cylinder(mesh, right)


def _near_vertex(mesh: Mesh, target, tol):
    tx, ty, tz = target
    return any(abs(x - tx) <= tol and abs(y - ty) <= tol and abs(z - tz) <= tol for x, y, z in mesh.vertices)


def _has_rect_outline(mesh: Mesh, check):
    width = float(check["width"])
    height = float(check["height"])
    tol = float(check.get("tol", 0.75))
    for z in check["zs"]:
        for x in (-width / 2, width / 2):
            for y in (-height / 2, height / 2):
                if not _near_vertex(mesh, (x, y, float(z)), tol):
                    return False
    return True


def _has_box_outline(mesh: Mesh, check):
    tol = float(check.get("tol", 1.0))
    for x in check["xs"]:
        for y in check["ys"]:
            for z in check["zs"]:
                if not _near_vertex(mesh, (float(x), float(y), float(z)), tol):
                    return False
    return True


def _cluster_count(values, gap):
    if not values:
        return 0
    values = sorted(values)
    clusters = 1
    last = values[0]
    for value in values[1:]:
        if value - last > gap:
            clusters += 1
        last = value
    return clusters


def _has_rib_clusters(mesh: Mesh, check):
    xs = []
    for x, y, z in mesh.vertices:
        if check["x_range"][0] <= x <= check["x_range"][1] and check["y_range"][0] <= y <= check["y_range"][1] and check["z_range"][0] <= z <= check["z_range"][1]:
            xs.append(x)
    return _cluster_count(xs, float(check.get("gap", 8.0))) >= int(check["count"])


def _has_raised(mesh: Mesh, check):
    pts = [p for p in mesh.vertices if p[2] >= float(check["z_min"])]
    if len(pts) < int(check.get("min_points", 8)):
        return False
    return (max(p[0] for p in pts) - min(p[0] for p in pts) >= float(check["x_span"]) and
            max(p[1] for p in pts) - min(p[1] for p in pts) >= float(check["y_span"]))


def _has_steps(mesh: Mesh, check):
    tol = float(check.get("tol", 0.75))
    depth = float(check["depth"])
    for item in check["levels"]:
        z = float(item["top"])
        width = float(item["width"])
        for x in (-width / 2, width / 2):
            for y in (-depth / 2, depth / 2):
                if not _near_vertex(mesh, (x, y, z), tol):
                    return False
    return True


def _has_angular_clusters(mesh: Mesh, check):
    center = check.get("center", [0.0, 0.0])
    r0, r1 = check["radius_range"]
    z0, z1 = check["z_range"]
    angles = []
    for x, y, z in mesh.vertices:
        r = math.hypot(x - center[0], y - center[1])
        if float(r0) <= r <= float(r1) and float(z0) <= z <= float(z1):
            deg = math.degrees(math.atan2(y - center[1], x - center[0]))
            if deg < 0:
                deg += 360
            angles.append(deg)
    if not angles:
        return False
    angles.sort()
    clusters = 1
    last = angles[0]
    gap = float(check.get("gap", 6.0))
    for angle in angles[1:]:
        if angle - last > gap:
            clusters += 1
        last = angle
    if angles[0] + 360 - angles[-1] <= gap and clusters > 1:
        clusters -= 1
    return clusters >= int(check["count"])


def _line_loops(segments):
    # DXF LINE entities can arrive in either direction and in any order.
    neighbours = {}
    for start, end in segments:
        if start == end or end in neighbours.get(start, ()):
            raise ValueError("degenerate or duplicate edge")
        neighbours.setdefault(start, []).append(end)
        neighbours.setdefault(end, []).append(start)
    if any(len(others) != 2 for others in neighbours.values()):
        raise ValueError("open or branching outline")
    loops = []
    while neighbours:
        start = next(iter(neighbours))
        point, previous = start, None
        loop = []
        while True:
            loop.append(point)
            a, b = neighbours.pop(point)
            previous, point = point, a if a != previous else b
            if point == start:
                break
        loops.append(loop)
    return loops


def _parse_dxf(path: Path):
    raw = path.read_text(encoding="utf-8", errors="strict").splitlines()
    if len(raw) % 2:
        raise ValueError("incomplete DXF group")
    records = []
    for code, value in zip(raw[::2], raw[1::2]):
        code, value = int(code), value.strip()
        if code == 0:
            records.append((value, []))
        elif records:
            records[-1][1].append((code, value))
    circles, segments = [], []
    entities = False
    vertices = None
    def xy(x, y):
        return (round(float(x), 6), round(float(y), 6))
    def add_polyline(points, closed):
        if closed and points[-1] != points[0]:
            points.append(points[0])
        segments.extend(zip(points, points[1:]))
    for kind, groups in records:
        props = dict(groups)
        if kind == "SECTION":
            entities = props.get(2) == "ENTITIES"
        elif kind == "ENDSEC":
            entities = False
        elif entities and kind == "LINE":
            segments.append((xy(props[10], props[20]), xy(props[11], props[21])))
        elif entities and kind == "CIRCLE":
            circles.append((*xy(props[10], props[20]), float(props[40])))
        elif entities and kind == "LWPOLYLINE":
            xs = [v for k, v in groups if k == 10]
            ys = [v for k, v in groups if k == 20]
            if len(xs) != len(ys) or any(float(v) for k, v in groups if k == 42):
                raise ValueError("invalid or curved polyline")
            add_polyline([xy(x, y) for x, y in zip(xs, ys)], int(props.get(70, 0)) & 1)
        elif entities and kind == "POLYLINE":
            vertices = []
            closed = int(props.get(70, 0)) & 1
        elif entities and kind == "VERTEX" and vertices is not None:
            if float(props.get(42, 0)) != 0:
                raise ValueError("curved legacy polyline")
            vertices.append(xy(props[10], props[20]))
        elif entities and kind == "SEQEND" and vertices is not None:
            add_polyline(vertices, closed)
            vertices = None
        elif entities:
            raise ValueError("unsupported outline entity")
    if vertices is not None:
        raise ValueError("unterminated polyline")
    return circles, _line_loops(segments)


def _polygon_hole(points, cx, cy, radius, tol):
    # Check the chords as well as their endpoints, including one full winding.
    points = [(x - cx, y - cy) for x, y in points]
    if any(abs(math.hypot(x, y) - radius) > tol for x, y in points):
        return False
    winding = 0.0
    for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
        if abs(math.hypot((x + u) / 2, (y + v) / 2) - radius) > tol:
            return False
        winding += math.atan2(x * v - y * u, x * u + y * v)
    return math.isclose(abs(winding), 2 * math.pi, abs_tol=1e-5)


def _rectangle(points, spec):
    cx, cy = spec["center"]
    width, height, tol = spec["width"], spec["height"], spec["tol"]
    x_sides = (cx - width / 2, cx + width / 2)
    y_sides = (cy - height / 2, cy + height / 2)
    area2 = 0.0
    for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
        if not (any(max(abs(x-s), abs(u-s)) <= tol for s in x_sides)
                or any(max(abs(y-s), abs(v-s)) <= tol for s in y_sides)):
            return False
        area2 += x*v - y*u
    return abs(abs(area2) / 2 - width * height) <= 2 * tol * (width + height)


def _run_mesh_check(mesh: Mesh, check):
    kind = check["kind"]
    if kind == "cylinder":
        return _has_cylinder(mesh, check)
    if kind == "circle_at":
        return _has_circle_at(mesh, check)
    if kind == "slot":
        return _has_slot(mesh, check)
    if kind == "rib_clusters":
        return _has_rib_clusters(mesh, check)
    if kind == "rect_outline":
        return _has_rect_outline(mesh, check)
    if kind == "box_outline":
        return _has_box_outline(mesh, check)
    if kind == "raised":
        return _has_raised(mesh, check)
    if kind == "steps":
        return _has_steps(mesh, check)
    if kind == "angular_clusters":
        return _has_angular_clusters(mesh, check)
    return False


def _evaluate_mesh(path: Path) -> bool:
    mesh = Mesh(_mesh_triangles(path))
    if len(mesh.triangles) < int(SPEC.get("min_triangles", 1)):
        return False
    if len(mesh.vertices) < int(SPEC.get("min_vertices", 8)):
        return False
    tol = float(SPEC.get("bbox_tol", 1.0))
    if "bbox" in SPEC and not _bbox_ok(mesh, SPEC["bbox"], tol):
        return False
    if "bbox_sorted_xy" in SPEC:
        actual = sorted(mesh.extents[:2])
        expected = sorted([float(v) for v in SPEC["bbox_sorted_xy"]])
        if any(abs(a - b) > tol for a, b in zip(actual, expected)):
            return False
    if "z_extent" in SPEC and abs(mesh.extents[2] - float(SPEC["z_extent"])) > tol:
        return False
    if "center" in SPEC:
        center_tol = float(SPEC.get("center_tol", tol))
        if any(abs(a - b) > center_tol for a, b in zip(mesh.center, SPEC["center"])):
            return False
    return all(_run_mesh_check(mesh, check) for check in SPEC.get("checks", []))


def _evaluate_dxf(path: Path) -> bool:
    circles, loops = _parse_dxf(path)
    rectangle = next(check for check in SPEC["checks"] if check["kind"] == "dxf_rect")
    tol = rectangle["tol"]
    for hole in (check for check in SPEC["checks"] if check["kind"] == "dxf_circle"):
        cx, cy = hole["center"]
        radius = hole["radius"]
        analytic = next((c for c in circles if math.hypot(c[0]-cx, c[1]-cy) <= tol
                         and abs(c[2] - radius) <= tol), None)
        if analytic is not None:
            circles.remove(analytic)
        else:
            polygon = next((p for p in loops if _polygon_hole(p, cx, cy, radius, tol)), None)
            if polygon is None:
                return False
            loops.remove(polygon)
    return not circles and len(loops) == 1 and _rectangle(loops[0], rectangle)


def _evaluate_csg(path: Path) -> bool:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if len(text) < int(SPEC.get("min_size", 1)):
        return False
    return all(token in text for token in SPEC.get("tokens", []))


def evaluate() -> bool:
    path = OUTPUT_ROOT / SPEC["output"]
    if not path.exists() or path.stat().st_size <= 0:
        return False
    suffix = path.suffix.lower()
    if suffix == ".dxf":
        return _evaluate_dxf(path)
    if suffix == ".csg":
        return _evaluate_csg(path)
    return _evaluate_mesh(path)


if __name__ == "__main__":
    try:
        ok = evaluate()
    except Exception:
        ok = False
    print("True" if ok else "False")
