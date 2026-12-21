from pathlib import Path
from shutil import which
import subprocess
import tempfile
import os
import glob
import re
import math
import struct

FLUENT_EXEC_FILE = r"C:\Program Files\ANSYS Inc\v261\fluent\ntbin\win64\fluent.exe"

DESKTOP = Path(r"C:\Users\user\Desktop")
CASE_FILE = DESKTOP / "couette.cas"
DATA_FILE = DESKTOP / "couette.dat"
REQUIRED_FILES = [CASE_FILE, DATA_FILE]


def is_nonempty_file(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 0


def find_fluent_executable() -> str:
    explicit = Path(FLUENT_EXEC_FILE)
    if explicit.exists() and explicit.is_file():
        return str(explicit)

    cmd = which("fluent")
    if cmd:
        return cmd

    candidates = []
    for key, value in os.environ.items():
        if key.startswith("AWP_ROOT"):
            candidates.append(Path(value) / "fluent" / "ntbin" / "win64" / "fluent.exe")

    for pattern in [
        r"C:\Program Files\ANSYS Inc\ANSYS Student\v*\fluent\ntbin\win64\fluent.exe",
        r"C:\Program Files\ANSYS Inc\v*\fluent\ntbin\win64\fluent.exe",
    ]:
        for p in glob.glob(pattern):
            candidates.append(Path(p))

    for p in candidates:
        if p.exists() and p.is_file():
            return str(p)
    raise FileNotFoundError("Fluent executable not found in PATH or common install paths")


LENGTH = 0.1
HEIGHT = 0.002
SPEED = 1.0
CELL_SIZE = None
MIN_LAYERS = 2
ITERATION_LIMIT = None
DRIVEN = 'top'
LEFT = 'left'
RIGHT = 'right'
REPORT_SIDE = 'top'
SHEAR = True
SHEAR_LIMIT = 100
METRIC_KEY = 'top_wall_shear_pa'
BOUNDARIES = {'bottom': ('wall',), 'top': ('wall',), 'left': ('symmetry', 'periodic', 'periodic-shadow'), 'right': ('symmetry', 'periodic', 'periodic-shadow')}


def _read_case_form(text, start):
    # Fluent's legacy case combines binary mesh data with Scheme settings.
    # Read one form so a different zone or material cannot satisfy this check.
    tokens = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
    stack = []
    for match in tokens.finditer(text, start):
        token = match.group()
        if token == "(":
            group = []
            if stack:
                stack[-1].append(group)
            stack.append(group)
        elif token == ")":
            group = stack.pop()
            if not stack:
                return group
        else:
            stack[-1].append(token.strip('"'))
    raise ValueError("Incomplete Fluent case settings")


def _fluid_materials_match(case_text):
    table = re.search(r"(?m)^[ \t]*\(materials\s+\(", case_text)
    zones = re.finditer(r"(?m)^[ \t]*\((?:39|45)\s+\(\s*\w+\s+fluid\s+", case_text)
    if not table:
        return False
    try:
        fluids = {entry[0]: entry[2:] for entry in _read_case_form(case_text, table.start())[1]
                  if entry[1] == "fluid"}
        assigned = set()
        for zone in zones:
            settings = _read_case_form(case_text, zone.start())[2]
            material = next(item for item in settings if item[:2] == ["material", "."])
            assigned.add(material[2])
        for name in assigned:
            properties = {item[0]: item[1] for item in fluids[name] if len(item) > 1}
            for label, target in (("density", 998.2), ("viscosity", 0.001003)):
                active = properties[label]
                if active[:2] != ["constant", "."] or not math.isclose(float(active[2]), target, rel_tol=1e-4):
                    return False
        return bool(assigned)
    except (KeyError, IndexError, TypeError, ValueError, StopIteration):
        return False


class NativeFormat(Exception):
    """Fluent must re-export this serialization before its fields can be inspected."""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _section_values(blob, offset, count, code, section):
    if section < 1000:
        end = blob.find(b")", offset)
        require(end > offset and re.match(rb"\)\s*\)", blob[end:end + 20]), "incomplete Fluent ASCII section")
        tokens = blob[offset:end].split()
        require(len(tokens) == count, "wrong ASCII element count")
        return tuple(int(t, 16) if code == "i" else float(t) for t in tokens)
    width = struct.calcsize("<" + code)
    end = offset + count * width
    require(0 < count and end <= len(blob), "truncated Fluent section")
    # Case sections and solution sections close their inner parentheses differently.
    tail = rb"\)?\s*End of Binary Section\s+" + str(section).encode() + rb"\)+"
    require(re.match(tail, blob[end:end + 64]), "incomplete Fluent binary section")
    return struct.unpack_from("<" + str(count) + code, blob, offset)


def _constant(entry):
    if entry[:1] == ["."]:
        return float(entry[1])
    for item in entry:
        if isinstance(item, list) and item[:1] == ["profile"] and any(item[1:]):
            raise NativeFormat("active profile requires native inspection")
    for item in entry:
        if isinstance(item, list) and item[:2] == ["constant", "."]:
            return float(item[2])
    raise NativeFormat("unsupported boundary setting")


def _case_settings(blob):
    text = blob.decode("latin-1")
    start = re.search(r"(?m)^\(case-config\s", text)
    if not start:
        raise NativeFormat("unrecognized case settings")
    flags = {k: v for k, _, v in _read_case_form(text, start.start())[1]}
    for k in ("rp-seg?", "rp-lam?", "rp-visc?"):
        require(flags.get(k) == "#t", "requires " + k)
    for k in ("rp-axi?", "rp-3d?", "rp-unsteady?", "rp-turb?"):
        require(flags.get(k) == "#f", "unexpected " + k)
    require(_fluid_materials_match(text), "wrong fluid density or viscosity")
    require(re.search(r"(?m)^\(flow/scheme\s+20\)", text), "requires SIMPLE coupling")
    schemes = dict(re.findall(r"(?m)^\((mom|pressure)/scheme\s+(\d+)\)", text))
    if any(key not in schemes for key in ("mom", "pressure")):
        raise NativeFormat("discretization settings unavailable")
    require(schemes["mom"] != "0", "first-order momentum scheme")
    require(schemes["pressure"] == "12", "requires second-order pressure interpolation")

    zones = {}
    fluid_ids = []
    for match in re.finditer(r"(?m)^\((?:39|45)\s+\(\s*\w+\s+", text):
        _, header, settings = _read_case_form(text, match.start())
        number, kind, name = int(header[0]), header[1], header[2]
        if kind == "fluid":
            fluid_ids.append(number)
        if name in BOUNDARIES:
            require(name not in zones, "duplicate boundary name")
            params = {k: vs for k, *vs in settings}
            zones[name] = (number, kind, params)
    require(set(zones) == set(BOUNDARIES), "missing required boundary zone")
    for name, (_, kind, params) in zones.items():
        require(kind in BOUNDARIES[name], "wrong boundary type " + name)
        if kind == "wall":
            require(_constant(params["shear-bc"]) == 0, "wall must have no slip")
            if params.get("components?") == [".", "#t"] and params.get("rotating?") == [".", "#f"]:
                target = SPEED if name == DRIVEN else 0.
                require(math.isclose(_constant(params["u"]), target, abs_tol=1e-6)
                        and abs(_constant(params["v"])) < 1e-6, "wrong wall velocity setting on " + name)
        if kind == "pressure-outlet":
            require(abs(_constant(params["p"])) < 1e-6, "nonzero outlet gauge pressure")
        # Effective boundary velocities are checked on every saved face, below.
        if kind == "velocity-inlet":
            mode = _constant(params["velocity-spec"])
            if mode == 1:  # Cartesian components
                require(math.isclose(_constant(params["u"]), SPEED, rel_tol=1e-4)
                        and abs(_constant(params["v"])) < 1e-6, "wrong inlet velocity components")
            elif mode in (0, 2):  # Direction vector or normal to boundary
                require(math.isclose(_constant(params["vmag"]), SPEED, rel_tol=1e-4), "wrong inlet speed")
                if mode == 0:
                    direction = params["flow-direction-component"][0]
                    require(_constant(direction[0]) > 0 and abs(_constant(direction[1])) < 1e-6, "wrong inlet direction")
            else:
                raise NativeFormat("alternate inlet velocity definition")
    if any("periodic" in kind for _, kind, _ in zones.values()):
        require(all("periodic" in zones[side][1] for side in ("left", "right")), "unpaired periodic sides")
        grad = re.search(r"(?m)^\(periodic/pressure-derivative\s+([^\s)]+)\)", text)
        if not grad:
            raise NativeFormat("periodic pressure drop unavailable")
        require(abs(float(grad[1])) < 1e-9, "nonzero periodic driving pressure")
    return zones, fluid_ids, text


def _mesh(blob, zones, fluids):
    # Legacy mesh indices are hexadecimal. Data-file indices are decimal.
    sizes = []
    for section in (12, 13, 10):
        m = re.search(rb"(?m)^\(" + str(section).encode() + rb" \(0 1 ([0-9a-fA-F]+) ", blob)
        if not m:
            raise NativeFormat("nonlegacy mesh header")
        sizes.append(int(m[1], 16))
    cells, faces, nodes = sizes
    sections = re.compile(rb"(?m)^\(((?:[23]0)?(?:10|13)) \(([a-fA-F0-9 ]+)\)\s*\(")
    points = {}
    face_zones = {}
    ranges = {}
    for m in sections.finditer(blob):
        section = int(m[1])
        zone, first, last, kind, width = (int(x, 16) for x in m[2].split())
        length = last - first + 1
        if width != 2:
            raise NativeFormat("unsupported mesh encoding")
        if section % 100 == 10:
            values = _section_values(blob, m.end(), length * 2, "d" if section == 3010 else "f", section)
            points.update(zip(range(first, last + 1), zip(values[::2], values[1::2])))
        else:
            rows = _section_values(blob, m.end(), length * 4, "i", section)
            face_zones[zone] = tuple(zip(rows[::4], rows[1::4], rows[2::4], rows[3::4]))
            ranges[zone] = (first, last)
    if not points or not face_zones:
        raise NativeFormat("mesh needs a Fluent binary export")
    require(len(points) == nodes and sum(map(len, face_zones.values())) == faces, "incomplete mesh")
    cells_seen = 0
    for m in re.finditer(rb"(?m)^\((?:[23]0)?12 \(([a-fA-F0-9 ]+)\)", blob):
        header = [int(x, 16) for x in m[1].split()]
        if header[0] in fluids:
            z, first, last, kind, element = header
            if element == 0:
                raise NativeFormat("mixed cell encoding")
            require(element == 3, "mesh must be quadrilateral")
            ranges[z] = (first, last)
            cells_seen += last - first + 1
    require(cells_seen == cells, "incomplete fluid mesh")
    tol = min(LENGTH, HEIGHT) * 1e-4
    for x, y in points.values():
        require(-tol <= x <= LENGTH + tol and -tol <= y <= HEIGHT + tol, "wrong mesh extent")
    lengths = {}
    side_counts = {}
    cell_faces = {}
    for rows in face_zones.values():
        for a, b, c0, c1 in rows:
            require(a in points and b in points and a != b, "invalid face nodes")
            require(0 <= c0 <= cells and 0 <= c1 <= cells and c0 != c1, "invalid neighboring cells")
            for cell in (c0, c1):
                if cell:
                    cell_faces[cell] = cell_faces.get(cell, 0) + 1
    require(len(cell_faces) == cells and all(k == 4 for k in cell_faces.values()), "invalid quad connectivity")
    for side, (zone, _, _) in zones.items():
        horizontal = side in ("top", "bottom")
        axis = 1 if horizontal else 0
        expected = HEIGHT if side == "top" else LENGTH if side in ("right", "outlet") else 0.0
        rows = face_zones[zone]
        lengths[side] = []
        for a, b, c0, c1 in rows:
            p, q = points[a], points[b]
            require(abs(p[axis] - expected) <= tol and abs(q[axis] - expected) <= tol, "boundary on wrong side")
            require(0 in (c0, c1), "boundary face has two neighbor cells")
            lengths[side].append(math.dist(p, q))
        require(all(x > 0 for x in lengths[side]), "zero-length boundary")
        require(math.isclose(sum(lengths[side]), LENGTH if horizontal else HEIGHT, rel_tol=1e-4), "incomplete side")
        side_counts[side] = len(rows)
    nx, ny = side_counts["top"], side_counts[LEFT]
    require(nx == side_counts["bottom"] and ny == side_counts[RIGHT] and nx * ny == cells, "unstructured mesh")
    require(ny >= MIN_LAYERS, "insufficient layers through height")
    if CELL_SIZE:
        for side, distances in lengths.items():
            target = LENGTH if side in ("top", "bottom") else HEIGHT
            require(abs(len(distances) * CELL_SIZE / target - 1) <= 0.20, "wrong mesh spacing")
    # Periodic meshes store both face lists in the case. The data's grid
    # summary may count a paired face just once, while field indices still
    # refer to the full original case numbering.
    allowed_sizes = {tuple(sizes)}
    if any("periodic" in kind for _, kind, _ in zones.values()):
        periodic_ids = {zones["left"][0], zones["right"][0]}
        paired = set()
        for m in re.finditer(rb"(?m)^\(((?:[23]0)?18) \(([a-fA-F0-9 ]+)\)\s*\(", blob):
            first, last, first_zone, second_zone = (int(t, 16) for t in m[2].split())
            if {first_zone, second_zone} != periodic_ids:
                continue
            links = _section_values(blob, m.end(), 2 * (last - first + 1), "i", int(m[1]))
            for left, right in zip(links[::2], links[1::2]):
                for face, zone in ((left, first_zone), (right, second_zone)):
                    low, high = ranges[zone]
                    require(low <= face <= high and face not in paired, "invalid periodic partner")
                    paired.add(face)
                left_row = face_zones[first_zone][left - ranges[first_zone][0]]
                right_row = face_zones[second_zone][right - ranges[second_zone][0]]
                y1 = sorted(points[i][1] for i in left_row[:2])
                y2 = sorted(points[i][1] for i in right_row[:2])
                require(all(abs(a - b) <= tol for a, b in zip(y1, y2)), "misaligned periodic faces")
        if not paired:
            raise NativeFormat("periodic pair map unavailable")
        require(len(paired) == 2 * ny, "incomplete periodic face pairs")
        allowed_sizes.add((cells, faces - ny, nodes))
    return allowed_sizes, ranges, lengths


def _saved_fields(blob, sizes, ranges):
    grid = re.search(rb"(?m)^\(33 \((\d+) (\d+) (\d+)\)\)", blob)
    if not grid:
        raise NativeFormat("unrecognized data encoding")
    require(tuple(map(int, grid.groups())) in sizes, "case and data grids differ")
    fields = {}
    for m in re.finditer(rb"(?m)^\(([23]?300) \(([0-9 ]+)\)\s*\(", blob):
        var, z, components, _, _, first, last = map(int, m[2].split())
        section = int(m[1])
        values = _section_values(blob, m.end(), components * (last - first + 1), "d" if section == 3300 else "f", section)
        if var in (1, 19, 101, 102, 111, 112):
            require(ranges.get(z) == (first, last), "case and result zone indices differ")
            require(components == (3 if var == 19 else 1), "wrong field dimensions")
            require(all(map(math.isfinite, values)), "nonfinite field")
            require((z, var) not in fields, "ambiguous result field")
            fields[z, var] = values
    if not fields:
        raise NativeFormat("solution requires Fluent export")
    return fields


def _convergence(data, case):
    # Section 302 stores iteration, unscaled residual and scaling factor for each equation.
    # These cases use global scaled, non-normalized absolute residual criteria.
    required = {"residuals/scale?": "#t", "residuals/local?": "#f", "residuals/normalize?": "#f",
                "residuals/convergence-criterion-type": "0"}
    if not all("(" + k + " " + v + ")" in case for k, v in required.items()):
        raise NativeFormat("alternative residual monitor convention")
    settings = re.search(r"(?m)^\(residuals/settings\s", case)
    if not settings:
        raise NativeFormat("no saved residual settings")
    eq = {row[0]: row for row in _read_case_form(case, settings.start())[1]}
    history = {}
    for m in re.finditer(rb"(?m)^\(([23]?302) \((\d+) (\d+) 1 1\)\s*\(", data):
        section, n, identity = map(int, m.groups())
        if identity in (1, 14, 15):
            values = _section_values(data, m.end(), 3 * n, "d" if section == 3302 else "f", section)
            iteration, raw, scale = values[-3:]
            require(iteration > 0 and math.isfinite(iteration) and math.isfinite(raw) and raw >= 0, "invalid residual")
            if scale <= 0 or not math.isfinite(scale):
                raise NativeFormat("indeterminate scaled residual")
            history[identity] = iteration, raw / scale
    if set(history) != {1, 14, 15}:
        raise NativeFormat("missing residual history")
    if ITERATION_LIMIT and min(v[0] for v in history.values()) >= ITERATION_LIMIT:
        return
    for identity, name in ((1, "continuity"), (14, "x-velocity"), (15, "y-velocity")):
        rule = eq.get(name)
        if not rule or rule[3] != "#t":
            raise NativeFormat("alternate convergence criterion")
        # Use a stricter saved target when present. The standard Fluent absolute
        # criterion for these flow equations bounds how loose a submitted target can be.
        target = min(1e-3, float(rule[4]))
        require(0 < target and history[identity][1] <= target, name + " residual above convergence target")


def _assess(case_file, data_file):
    case, data = case_file.read_bytes(), data_file.read_bytes()
    # Legacy files consist of parenthesized sections. Exporter-specific trailing
    # comments are optional. Required binary and ASCII sections are length-checked.
    if not all(b.lstrip().startswith(b"(") and b.rstrip().endswith(b")") for b in (case, data)):
        raise NativeFormat("other or incomplete Fluent file")
    zones, fluid_ids, case_text = _case_settings(case)
    sizes, ranges, lengths = _mesh(case, zones, fluid_ids)
    fields = _saved_fields(data, sizes, ranges)

    def field(zone, variable):
        if (zone, variable) not in fields:
            raise NativeFormat("requested solution variable was not stored")
        return fields[zone, variable]

    for zone in fluid_ids:
        for var, target in ((101, 998.2), (102, 0.001003)):
            require(all(math.isclose(x, target, rel_tol=1e-4) for x in field(zone, var)), "wrong fluid in solution")
    u = [x for z in fluid_ids for x in field(z, 111)]
    for z in fluid_ids:
        field(z, 112)
        field(z, 1)
    require(max(u) > SPEED * 0.05 and max(u) - min(u) > SPEED * 0.01, "empty or uniform velocity field")
    require(max(map(abs, u)) < 3 * SPEED, "velocity inconsistent with the imposed driving speed")
    if DRIVEN == "top" and all(kind == "wall" for _, kind, _ in zones.values()):
        require(min(u) < 0, "closed cavity lacks return flow")
    for name, (z, kind, _) in zones.items():
        if kind == "wall" or name == "inlet":
            expected = SPEED if name == DRIVEN else 0.
            for var, target in ((111, expected), (112, 0.)):
                require(all(math.isclose(v, target, abs_tol=1e-5) for v in field(z, var)), "wrong saved velocity on " + name)
        if kind == "pressure-outlet":
            require(all(abs(v) < 1e-5 for v in field(z, 1)), "wrong saved outlet pressure")
            weights, velocity = lengths[name], field(z, 111)
            mean = sum(w * v for w, v in zip(weights, velocity)) / sum(weights)
            require(math.isclose(mean, SPEED, rel_tol=0.05), "inlet/outlet flow imbalance")
    _convergence(data, case_text)
    surface = zones[REPORT_SIDE][0]
    weights = lengths[REPORT_SIDE]
    if SHEAR:
        # SV_WALL_SHEAR is viscous force per face. Divide by the total
        # wetted area (face length times unit depth for a planar 2D case).
        force = field(surface, 19)
        result = sum(math.hypot(*force[i:i + 3]) for i in range(0, len(force), 3)) / sum(weights)
    else:
        result = sum(w * v for w, v in zip(weights, field(surface, 111))) / sum(weights)
    require(_valid_metric(result), "surface result outside range")
    return result


def _valid_metric(value):
    if SHEAR:
        return 1e-4 <= value <= SHEAR_LIMIT
    return math.isclose(value, SPEED, rel_tol=0.05)


def _native_export(case_file, data_file):
    # Re-export an alternate Fluent serialization in a fresh directory. Never
    # initialize or iterate here: that would replace a submitted result.
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        cas = case_file.resolve().as_posix()
        dat = data_file.resolve().as_posix()
        script = (f'/file/read-case "{cas}"\n/file/read-data "{dat}"\n'
                  '/file/cff-files? no\n/file/binary-files? yes\n/file/write-case-data verified.cas\n/exit yes\n')
        journal = work / "read.jou"
        journal.write_text(script, encoding="utf-8")
        proc = subprocess.run([find_fluent_executable(), "2ddp", "-g", "-i", journal.name], cwd=work,
                              capture_output=True, text=True, errors="replace", timeout=300)
        log = proc.stdout + "\n" + proc.stderr
        require(proc.returncode == 0 and not re.search(r"(?im)^\s*(?:error[: ]|fatal error)", log), "Fluent failed to load submission")
        return _assess(work / "verified.cas", work / "verified.dat")


def passes_process_checks(pred, case_file=None, data_file=None, mesh_file=None):
    if METRIC_KEY not in pred or not _valid_metric(pred[METRIC_KEY]):
        return False
    if case_file is None and data_file is None:
        return True
    if case_file is None or data_file is None:
        return False
    return _grade(Path(case_file), Path(data_file))


def _grade(case_file, data_file):
    try:
        if not is_nonempty_file(case_file) or not is_nonempty_file(data_file):
            return False
        try:
            _assess(case_file, data_file)
        except NativeFormat:
            _native_export(case_file, data_file)
        return True
    except (ValueError, KeyError, IndexError, TypeError, OSError, NativeFormat, subprocess.SubprocessError):
        return False


def evaluate():
    return _grade(CASE_FILE, DATA_FILE)


def main():
    print("True" if evaluate() else "False")


if __name__ == "__main__":
    main()
