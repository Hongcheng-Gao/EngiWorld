from __future__ import annotations

import base64
import importlib.util
import shutil
import tempfile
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

BUNDLE = {'eval_inner.py': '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'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['/home/user/Desktop/part.fbx']
INIT_MAP = [('dummy.fbx', '/home/user/Desktop/dummy.fbx'), ('scene.blend', '/home/user/Desktop/scene.blend')]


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
        module = _load_module(root)
        func = getattr(module, CALL_FUNC)
        args = [_resolve_arg(arg) for arg in CALL_ARGS]
        result = func(*args)
        return _is_pass(result)
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)
if __name__ == "__main__":
    print("True" if _run() else "False")
