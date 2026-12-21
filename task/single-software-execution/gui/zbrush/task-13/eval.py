from __future__ import annotations

import base64
import importlib.util
import shutil
import tempfile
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

BUNDLE = {'eval_inner.py': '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'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['C:\\Users\\user\\Desktop\\output.obj']
INIT_MAP = [('scene.obj', 'C:\\Users\\user\\Desktop\\scene.obj')]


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


def _materialize_desktop_view(root: Path) -> Path:
    stage = root / "_desktop_view"
    stage.mkdir(parents=True, exist_ok=True)
    if DESKTOP.exists():
        for item in DESKTOP.iterdir():
            if item.name in {"eval.py", "_runtime"}:
                continue
            dst = stage / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            elif item.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dst)
    for rel, desktop_path in INIT_MAP:
        src = Path(desktop_path)
        if src.exists():
            dst = stage / "initial_files" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return stage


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


def _resolve_arg(spec: str, desktop_view: Path):
    if spec == "__DESKTOP_DIR__":
        return str(desktop_view)
    desktop_prefix = str(DESKTOP)
    if spec.startswith(desktop_prefix):
        rel = spec[len(desktop_prefix):].lstrip("\\/")
        return str(desktop_view / Path(rel)) if rel else str(desktop_view)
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
        desktop_view = _materialize_desktop_view(root)
        module = _load_module(root)
        func = getattr(module, CALL_FUNC)
        args = [_resolve_arg(arg, desktop_view) for arg in CALL_ARGS]
        result = func(*args)
        return _is_pass(result)
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)
if __name__ == "__main__":
    print("True" if _run() else "False")
