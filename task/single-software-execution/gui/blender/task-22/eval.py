from __future__ import annotations

import base64
import importlib.util
import json
import subprocess
import shutil
import zlib
from pathlib import Path


DESKTOP = Path('/home/user/Desktop')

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

BLENDER_PATH = "blender"

BUNDLE = {'eval_inner.py': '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'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['/home/user/Desktop/answer.blend']
INIT_MAP = [('scene.blend', '/home/user/Desktop/scene.blend')]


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


def _have_bpy() -> bool:
    try:
        import bpy  # noqa: F401
        return True
    except Exception:
        return False


def _run_via_blender(root: Path) -> bool:
    result_path = root / "_blender_result.json"
    runner_path = root / "_blender_runner.py"
    added_paths = _bundle_python_paths(root)
    args = [_resolve_arg(arg) for arg in CALL_ARGS]
    runner_code = f"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path({str(root)!r})
RESULT_PATH = Path({str(result_path)!r})
CALL_FUNC = {CALL_FUNC!r}
CALL_ARGS = {args!r}
ADDED_PATHS = {added_paths!r}


def _is_pass(result):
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


spec = importlib.util.spec_from_file_location("eval_inner", ROOT / "eval_inner.py")
if spec is None or spec.loader is None:
    raise RuntimeError("unable to load eval_inner.py")
module = importlib.util.module_from_spec(spec)
sys.modules["eval_inner"] = module
for path in reversed(ADDED_PATHS):
    sys.path.insert(0, path)
try:
    spec.loader.exec_module(module)
    func = getattr(module, CALL_FUNC)
    value = func(*CALL_ARGS)
    RESULT_PATH.write_text(json.dumps({{"pass": _is_pass(value)}}), encoding="utf-8")
finally:
    for path in ADDED_PATHS:
        try:
            sys.path.remove(path)
        except ValueError:
            pass
"""
    runner_path.write_text(runner_code, encoding="utf-8")
    try:
        proc = subprocess.run(
            [BLENDER_PATH, "--background", "--factory-startup", "--python", str(runner_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
    except Exception:
        return False
    if result_path.exists():
        try:
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            return bool(payload.get("pass"))
        except Exception:
            return False
    # No result file means the checker never finished; that is a failure.
    return False




def _run() -> bool:
    if not check_no_gui_bypass(DESKTOP):
        return False

    import uuid

    runtime_base = Path(__file__).resolve().parent / "_runtime"
    runtime_base.mkdir(parents=True, exist_ok=True)
    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)
    root.mkdir(parents=True, exist_ok=False)
    try:
        _materialize_bundle(root)
        if _have_bpy():
            return _is_pass(_call_inner(root))
        return _run_via_blender(root)
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    print("True" if _run() else "False")
