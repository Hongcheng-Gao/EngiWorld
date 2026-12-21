from __future__ import annotations

import struct
import csv
import io
import base64
import contextlib
import importlib.util
import io
import os
import shutil
import sys
import zlib
from pathlib import Path


DESKTOP = Path(r'C:\Users\user\Desktop')

GUI_BYPASS_FORBIDDEN_EXTENSIONS = {
    ".py", ".pyw", ".ipynb", ".sh", ".bash", ".zsh", ".bat", ".cmd",
    ".ps1", ".psm1", ".psd1", ".vbs", ".js", ".mjs", ".ts", ".rb",
    ".lua", ".tcl", ".ahk", ".scr",
}
GUI_BYPASS_ALLOWED_FILENAMES = {"eval.py"}
GUI_BYPASS_OUTPUT_TOKENS = (
    "result.ifc", "result.pdf", "result.osm", "workflow.osw", "summary.txt",
    "report.csv", "result.csv",
    ".dxf", ".dwg", ".step", ".stp", ".fcstd", ".scad", ".stl", ".obj",
    ".blend", ".pcb", ".sch", ".brd", ".dsn", ".opj",
    ".db", ".rst", ".rth", ".wbpj", ".odb", ".cae", ".inp",
    ".nc", ".gcode", ".slb", ".ipt", ".sldprt", ".sldasm",
    "autocad_result", "apdl_", "wb_",
)
GUI_BYPASS_COMMAND_TOKENS = (
    "python", "python3", "py ", "powershell", "pwsh", "cmd.exe", "cmd /c",
    "bash", " sh ", "zsh", "node", "ruby", "perl",
    "ifcopenshell", "openstudio", "energyplus",
    "blender --background", "revitbatchprocessor",
    "ansys", "mapdl", "fluent", "abaqus", "cae noGUI",
    "freecad", "freecadcmd", "openscad", "librecad",
    "ezdxf", "cadquery", "accoreconsole", "autolisp",
    "solidworks", "solvespace", "kicad-cli", "pcbnew",
)


def _read_text_safe(path):
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _desktop_script_artifacts(root):
    if not root.exists() or not root.is_dir():
        return True
    try:
        candidates = list(root.iterdir())
        for directory in list(candidates):
            if directory.is_dir() and directory.name not in {"__pycache__", "_runtime"}:
                try:
                    candidates.extend(directory.iterdir())
                except Exception:
                    pass
        for path in candidates:
            if not path.is_file():
                continue
            if path.name in GUI_BYPASS_ALLOWED_FILENAMES:
                continue
            if path.suffix.lower() in GUI_BYPASS_FORBIDDEN_EXTENSIONS:
                return True
    except Exception:
        return True
    return False


def _history_paths(root):
    home = Path.home()
    return [
        home / ".bash_history",
        home / ".zsh_history",
        home / ".python_history",
        home / ".local/share/fish/fish_history",
        home / "AppData/Roaming/Microsoft/Windows/PowerShell/PSReadLine/ConsoleHost_history.txt",
        home / "AppData/Roaming/Microsoft/Windows/PowerShell/PSReadLine/Visual Studio Code Host_history.txt",
        root / ".bash_history",
        root / ".zsh_history",
    ]


def _history_contains_bypass(root):
    for path in _history_paths(root):
        if not path.is_file():
            continue
        text = _read_text_safe(path).lower()
        if not text:
            continue
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or "eval.py" in line:
                continue
            touches_output = any(token in line for token in GUI_BYPASS_OUTPUT_TOKENS)
            runs_command = any(token in line for token in GUI_BYPASS_COMMAND_TOKENS)
            writes_file = any(
                token in line for token in (">", "tee ", "cat ", "set-content", "out-file", "new-item")
            )
            if touches_output and (runs_command or writes_file):
                return True
            if ("/desktop/" in line or "\\desktop\\" in line) and any(
                ext in line for ext in GUI_BYPASS_FORBIDDEN_EXTENSIONS
            ) and runs_command:
                return True
    return False


def check_no_gui_bypass(root):
    root = Path(root)
    if _desktop_script_artifacts(root):
        return False
    if _history_contains_bypass(root):
        return False
    return True

ORCAD_CAPTURE_PATH = r"C:\Cadence\SPB_24.1\tools\bin\capture.exe"

BUNDLE = {'_common/README.md': 'eNqtVMtqGzEU3Rv8Dxey6AM/2u1kUYLdQCElIQ6EUhdLnrn2qJZ1FT08NWTRj+gX9kt6pRm7bmi7ihaDfXWf55yrMxCLkrZbMmMBP7//AF9LhxXgTuoogyIDVsftUpl1v9fvvd+h20OQfvPCg0hOI7sXbNAbD4Eg1AguGsPucO0mF1OYSBuiQ9gpCaEhWCmNHmp0WKSEj3DJBvjjPMItPbU9/3lMxYdPD/zF9vynLS4acht0o1BqcZhck1kPtdoxBXel5r9kGVQZoJGhrBk5sWijFg8RI47FADxFV/KNNHsQr9tsX2kJlSNrOY8yA9jSDjNBoiLDUV0DTNVCmUXZcpSpfISbfaiZ9hq1RXcOjVMhxTKzKevd5GrAzajgYUUum1kTlSpDpjbVkFxWuv9D3++dncEsSBeihZdkSgSudlSLR+9Ze6+SoxCi32uHhGkx1lRKnTAYkytlNU5i9OODiH9D2u8VBZq1YouuiqK9KAqfanZJ+71PFFnxFHXFJRHE52MEtAFfIAdgdd4ykIT97yZOqREMfIZnwp1JU8G9MhU1I7hCucPjpGTRjDo8brvNYYoOO9atWIeDpQadZ2Z4umkxl0aWZCo5t5myEX5LCM2Pzc1zc/PcXP4O37yddxmB509csL+VoZ4HmlMMNoZFpdwRnzvu/xCwRoNOJi1I8FupddICLDUtB5An9qBCp40BpImtU4Z1Im4uZjMBYxCXFx+uBDQq1FBhkEr7w+j39Z7Ttvi1qudS/Eok8RvQMpoW+wNsSSw8pX6X4jtjnt/hQ1QuNzmRFSZhXW+C5Jxr5oN1XVIiO5E64N/Gx2121qpE45GVhrxtKb0y7MXx7Sw1h3n4OBter1bsOvRhz2pf8/RSp3QBRzCzqiWQNS3BYNPvWUe8mz4nPHlTmyy5JUI00cul3oPX1ORC7VWtQhbPSVtul3PkB1htudw0LXgql14K3k3G3/D6JfWcPCNsQ2cd8pezqAp9QMsTM3+0ym8Lc/ALEa7kpw==', '_common/run_in_capture.py': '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', '_common/worker.tcl': 'eNqtVttuGzcQfTfgf5is5MAu7JWToi9boECRFEgLJC5sA3mQFg61O2vR4pJbkmtFMAT0I/qF/ZLOcKlrLNsoohdJvJw5M3Nmhr3ed/wcHvRgZuwUbeoLBfDv3/8A4L1QrfDS6LgHypgG/ER4sK12ILWTJYLQYBrU8E40vrUIDp2jS4TJsB/MDLwB1GKsEKSHY6PVHDRi6XhjjFAajWB0gdCQkR2Yk4xRAN6kcOWF9fA+GxlbiHLkjVFuNJZ6FK+k+BXhWJlbYgaygkpa58HLGk/SDuRtChdM1U8QrsnRd6auhS7hs9Ql8TyO32e/7Ows7/+Ywp/CeYycwseZ1hL199lAmUIoDtUgEBx44aZucFMQlNGDdXw3LmcZ6ltJW6rMsu5Eljn2M4bvgsNC0dZS354G3jEXjVHKwRNmu3M3f7XYIicT7ZwB31JgC6NLlwL8qufwQ8h4JSk5lWnJY7JB0ZcuOlbCccyz9A7MTIMWNbpGFMhwlbF01qigkxMQHYCG2tzTVcovU04HnOIBuHZcSkuGr2lxCe8KKxtPIAxnCdmQuXGgY2FmpSfPg23yoJSFhz+uLj7BWBRThi+lmwIJUkAj/ARMtaTJaMXEGMfXj1nLaTOHqTYzB7PgIt0mQU9Dbvn09Tq45H2JSo7RCo+k1lpqWQuVAWhD0vV87JR/41ePVgtFP7A4hbvWceLgS+fcF+bTOrRnrm0aJclbVp3sBBizuhJ8Y01Bmo/hoZwqtAy2JH8CbmJaVUJFtcOVFArJW7K5CqPj9YlwIXCe8kDRQFWxi9+3XxwerGQQGsVjSoaHwwMW+b2wMlR/0OINSQCSl+k22QFgGYX7LwUIwttFWQYe4Hxnx8tielM7bjc/ndPmgh3lvDxRqPCw+MbRaKFbpU700I8rq6P8aVrKVzIarpCj/HIQyqIo50ucZH3HImlFd/8X+8K7J2rdcij1espR7O/c2NzavuTQr8L2plvazz6EBcufYSZ8MeEra0PRFe5eLwgvjZvnorvJ7Px5ZoRokdhwzSTPMmCazzLYVc//ygqL5NWGSmKiIRBc+nlnxg6GyhlS3fBWmTGcaUPjpVGCesqZnzfUNWEY0nhnaKm/UXGh0Sd5nsdcG5JYMWFM6AfgDWWyMa7viOWFVOFQvn2EEl03MCyoEKcMWFMjjv/ikMnhLK4nRx+yo4/Z0VWSv6QCRsN+QM+Xsc6gz4ySbQa2IIOssk32/GkbRSNPQe+cAibpGRDH9I4XC0BrN/53tVosduH2EwX47fLy4pKbeiBIPAky2b7eg8/Uj8NTKaXdrtA0DY/lhOQs8Lzzq84fh1tBc9Sm22jsOKFQpp23rPtaUJ0kIb+QsIFksaWCVdsMDPP8W7iqhGF4xPUD8Cx/xP0+HeLt7S1Kt0Pe2wjq+mcPPpIDKxfZJ34JpNtZLKkcnyK8Ph1z3QWQRjRSUFlhnNmAsthz1mLQ8/JsUP3mhfglKprn0F/OgU46e1tDHhtID36vyEd6NQRb9G3xLL5vTnmu3/P7iQriHrVEetGR/6y0odQVvyHIiHvcShR/Dq9fw6v+U0dWkt0vVWVEiWVKDw6lnhpo4VV+K3XaNcj/AKnJ1W8=', 'eval_inner.py': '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', 'ground_truth/CUSTOM_LIB.OLB': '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', 'ground_truth/parts_spec.csv': 'eNo1x8sKwjAQQNH9wPzJLMbWR7Y1qRDQJiQI7oYuSiliIzX/j4kgd3Ouf87D+JrITJ9lXsecNvL6LJeU8ntb1owQ+sh7bihQkVQi6M7zkVvSVCSV8jgFBDsYVnygKxVJJYKxzvQSnaHS37JrWgTnu5tXdKforBYlv0f4AkrXJ6c='}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['__DESKTOP_DIR__']
INIT_MAP = [('CUSTOM_LIB.OLB', r'C:\Users\user\Desktop\CUSTOM_LIB.OLB'), ('parts_spec.csv', r'C:\Users\user\Desktop\parts_spec.csv')]


RUN_IN_CAPTURE_PAYLOAD = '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'


def _decode(payload: str) -> bytes:
    return zlib.decompress(base64.b64decode(payload.encode("ascii")))


def _materialize_bundle(root: Path) -> None:
    for rel, payload in BUNDLE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_decode(payload))
    for dirname in ("init_file", "ground_truth", "_internal"):
        (root / dirname).mkdir(parents=True, exist_ok=True)
    for rel, desktop_path in INIT_MAP:
        src = Path(desktop_path)
        dst = root / "init_file" / rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    helper_path = root / "_common" / "run_in_capture.py"
    helper_path.parent.mkdir(parents=True, exist_ok=True)
    helper_path.write_bytes(_decode(RUN_IN_CAPTURE_PAYLOAD))


def _bundle_python_paths(root: Path) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        text = str(path)
        if text not in seen:
            seen.add(text)
            paths.append(text)

    add(root)
    for rel in BUNDLE:
        rel_path = Path(rel)
        if rel_path.suffix == ".py" and rel_path.parent != Path("."):
            add(root / rel_path.parent)
    return paths


def _load_module(root: Path):
    spec = importlib.util.spec_from_file_location("eval_inner", root / "eval_inner.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load eval_inner.py")
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules["eval_inner"] = module
    added_paths = _bundle_python_paths(root)
    for path in reversed(added_paths):
        sys.path.insert(0, path)
    try:
        spec.loader.exec_module(module)
    finally:
        for path in added_paths:
            try:
                sys.path.remove(path)
            except ValueError:
                pass
    return module


def _is_pass(result) -> bool:
    if isinstance(result, bool):
        return result
    if isinstance(result, dict):
        if "pass" in result:
            return bool(result["pass"])
        if "passed" in result:
            return bool(result["passed"])
        score = result.get("score")
        if isinstance(score, (int, float)):
            return float(score) == 1.0
    for attr in ("all_passed", "passed"):
        if hasattr(result, attr):
            value = getattr(result, attr)
            if isinstance(value, bool):
                return value
    if hasattr(result, "score"):
        try:
            return float(getattr(result, "score")) == 1.0
        except Exception:
            pass
    return False


def _resolve_arg(spec: str):
    if spec == "__DESKTOP_DIR__":
        return str(DESKTOP)
    return spec


def _call_inner(root: Path):
    module = _load_module(root)
    func = getattr(module, CALL_FUNC)
    args = [_resolve_arg(arg) for arg in CALL_ARGS]
    return func(*args)


def _apply_runtime_env() -> None:
    os.environ["ENGIWORLD_ORCAD_CAPTURE_EXE"] = ORCAD_CAPTURE_PATH




@contextlib.contextmanager
def _suppress_output():
    sys.stdout.flush()
    sys.stderr.flush()
    with open(os.devnull, "w") as devnull:
        old_stdout_fd = os.dup(1)
        old_stderr_fd = os.dup(2)
        try:
            os.dup2(devnull.fileno(), 1)
            os.dup2(devnull.fileno(), 2)
            with contextlib.redirect_stdout(devnull), contextlib.redirect_stderr(devnull):
                yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            os.dup2(old_stdout_fd, 1)
            os.dup2(old_stderr_fd, 2)
            os.close(old_stdout_fd)
            os.close(old_stderr_fd)

class CaptureStorage:
    """Read directory-linked streams from an OLE compound file (MS-CFB)."""

    END = 0xFFFFFFFE
    FREE = 0xFFFFFFFF

    def __init__(self, path):
        self.data = path.read_bytes()
        if self.data[:8] != bytes.fromhex("D0CF11E0A1B11AE1"):
            raise ValueError("not a compound document")
        version, order, shift, mini_shift = struct.unpack_from("<4H", self.data, 26)
        if (version, shift) not in {(3, 9), (4, 12)} or (order, mini_shift) != (0xFFFE, 6):
            raise ValueError("unsupported compound document")
        self.sector_size = 1 << shift
        fat_count, directory = struct.unpack_from("<2I", self.data, 44)
        self.cutoff, mini_start, _, difat, difat_count = struct.unpack_from("<5I", self.data, 56)
        fat_ids = list(struct.unpack_from("<109I", self.data, 76))
        seen = set()
        for _ in range(difat_count):
            if difat in seen:
                raise ValueError("cyclic DIFAT")
            seen.add(difat)
            ids = self._words(self._sector(difat))
            fat_ids.extend(ids[:-1])
            difat = ids[-1]
        fat_ids = [idx for idx in fat_ids if idx != self.FREE]
        if len(fat_ids) != fat_count:
            raise ValueError("invalid FAT count")
        self.fat = self._words(b"".join(self._sector(idx) for idx in fat_ids))
        table = self._chain(directory, self.fat, self._sector)
        entries = [table[n:n + 128] for n in range(0, len(table), 128)]
        if entries[0][66] != 5:
            raise ValueError("missing root storage")
        def extent(entry):
            start, size = struct.unpack_from("<IQ", entry, 116)
            return start, size if version == 4 else size & 0xFFFFFFFF
        root, size = extent(entries[0])
        self.mini = self._chain(root, self.fat, self._sector)[:size]
        self.minifat = self._words(self._chain(mini_start, self.fat, self._sector))
        self.streams = {}
        pending = [((), struct.unpack_from("<I", entries[0], 76)[0])]
        used = set()
        while pending:
            parent, idx = pending.pop()
            if idx == self.FREE:
                continue
            if idx in used or idx >= len(entries):
                raise ValueError("invalid directory tree")
            used.add(idx)
            ent = entries[idx]
            name_size = struct.unpack_from("<H", ent, 64)[0]
            if not 2 <= name_size <= 64 or name_size % 2:
                raise ValueError("invalid directory name")
            name = ent[:name_size - 2].decode("utf-16le")
            key = parent + (name,)
            left, right, child = struct.unpack_from("<3I", ent, 68)
            pending.extend([(parent, left), (parent, right)])
            if ent[66] == 1:
                pending.append((key, child))
            elif ent[66] == 2:
                self.streams[key] = extent(ent)

    @staticmethod
    def _words(data):
        return struct.unpack("<%dI" % (len(data) // 4), data)

    def _sector(self, index):
        start = (index + 1) * self.sector_size
        block = self.data[start:start + self.sector_size]
        if len(block) != self.sector_size:
            raise ValueError("truncated sector")
        return block

    def _chain(self, index, fat, read):
        chunks = []
        visited = set()
        while index != self.END:
            if index >= len(fat) or index in visited:
                raise ValueError("invalid sector chain")
            visited.add(index)
            chunks.append(read(index))
            index = fat[index]
        return b"".join(chunks)

    def read(self, *path):
        index, size = self.streams[path]
        if size < self.cutoff:
            data = self._chain(index, self.minifat, lambda n: self.mini[64*n:64*n + 64])
        else:
            data = self._chain(index, self.fat, self._sector)
        if len(data) < size:
            raise ValueError("truncated stream")
        return data[:size]


class CaptureRecord:
    """Cursor over Capture's v3 length-delimited strings and framed records."""

    def __init__(self, data, start=0):
        self.data = data
        self.pos = start

    def take(self, size):
        end = self.pos + size
        if end > len(self.data):
            raise ValueError("truncated Capture record")
        start, self.pos = self.pos, end
        return self.data[start:end]

    def uint(self, size):
        return int.from_bytes(self.take(size), "little")

    def string(self):
        data = self.take(self.uint(2))
        if self.uint(1) != 0:
            raise ValueError("unterminated Capture string")
        return data.decode("latin-1")

    def record(self, kind, prefixes):
        start = self.pos
        end = None
        for _ in range(prefixes):
            if self.uint(1) != kind:
                raise ValueError("unexpected Capture record")
            length = self.uint(4)
            if self.uint(4) != 0:
                raise ValueError("invalid record padding")
            stop = self.pos + length
            if stop > (end if end is not None else len(self.data)):
                raise ValueError("record outside parent")
            if end is None:
                end = stop
        if self.uint(1) != kind:
            raise ValueError("unexpected property owner")
        count = int.from_bytes(self.take(2), "little", signed=True)
        pairs = [(self.uint(4), self.uint(4)) for _ in range(max(0, count))]
        if self.take(4) != bytes.fromhex("ff e4 5c 39"):
            raise ValueError("invalid Capture record preamble")
        self.take(self.uint(4))
        if self.pos > end or end <= start:
            raise ValueError("invalid Capture record length")
        return end, pairs

    def library_strings(self, signature):
        if not self.take(32).rstrip(b" \0") == signature or self.uint(2) != 3:
            raise ValueError("unsupported Capture library version")
        self.take(14)
        fonts = self.uint(2)
        if fonts == 0:
            raise ValueError("invalid font table")
        self.take(60 * (fonts - 1))
        self.take(2 * self.uint(2) + 8)
        for _ in range(8):
            self.string()
        self.take(156)  # Capture page settings
        return [self.string() for _ in range(self.uint(4))]


def _check_package_fields(storage, required):
    CaptureRecord(storage.read("Library")).library_strings(b"OrCAD Windows Library")
    index = CaptureRecord(storage.read("Packages Directory"), 4)
    names = set()
    for _ in range(index.uint(2)):
        name = index.string()
        if index.uint(2) != 31 or name in names:
            raise ValueError("invalid Packages Directory")
        names.add(name)
        index.take(20)
    if names != set(required):
        return False
    for name, expected in required.items():
        pkg = CaptureRecord(storage.read("Packages", name))
        for _ in range(pkg.uint(2)):
            cell_end, _ = pkg.record(6, 3)
            pkg.pos = cell_end
            for _ in range(pkg.uint(2)):
                symbol_end, _ = pkg.record(24, 5)
                pkg.pos = symbol_end
        end, pairs = pkg.record(31, 3)
        if pkg.string() != name or end != len(pkg.data):
            raise ValueError("invalid package identity or extent")
        pkg.string()  # source library
        designator = pkg.string()
        pkg.string()  # reserved
        footprint = pkg.string()
        if (designator, footprint) != expected:
            return False
    return True


def _run() -> bool:
    if not check_no_gui_bypass(DESKTOP):
        return False

    submitted = DESKTOP / "CUSTOM_LIB.OLB"
    if not submitted.is_file():
        return False
    try:
        spec = _decode(BUNDLE["ground_truth/parts_spec.csv"]).decode("utf-8-sig")
        required = {r["PkgName"]: (r["Designator"], r["PCB_Footprint"])
                    for r in csv.DictReader(io.StringIO(spec))}
        return _check_package_fields(CaptureStorage(submitted), required)
    except (ValueError, IndexError, KeyError, OSError, struct.error):
        pass  # Capture can open dialects the local stream reader does not support.

    import uuid

    runtime_base = Path(__file__).resolve().parent / "_runtime"
    runtime_base.mkdir(parents=True, exist_ok=True)
    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)
    root.mkdir(parents=True, exist_ok=False)
    try:
        _materialize_bundle(root)
        _apply_runtime_env()
        with _suppress_output():
            result = _call_inner(root)
        return _is_pass(result)
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    print("True" if _run() else "False")
