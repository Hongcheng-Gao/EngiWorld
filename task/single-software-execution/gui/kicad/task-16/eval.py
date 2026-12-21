from __future__ import annotations

import base64
import importlib.util
import shutil
import tempfile
import zlib
from pathlib import Path


def _push_utf8_text_io():
    import builtins
    import pathlib

    orig_open = builtins.open
    orig_read_text = pathlib.Path.read_text

    def patched_open(file, mode='r', buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
        if 'b' not in mode and encoding is None:
            encoding = 'utf-8'
        return orig_open(file, mode, buffering, encoding, errors, newline, closefd, opener)

    def patched_read_text(self, encoding=None, errors=None):
        if encoding is None:
            encoding = 'utf-8'
        return orig_read_text(self, encoding=encoding, errors=errors)

    builtins.open = patched_open
    pathlib.Path.read_text = patched_read_text
    return orig_open, orig_read_text


def _pop_utf8_text_io(state):
    import builtins
    import pathlib

    orig_open, orig_read_text = state
    builtins.open = orig_open
    pathlib.Path.read_text = orig_read_text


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

BUNDLE = {'common/__init__.py': 'eNoDAAAAAAE=', 'common/sexp.py': 'eNqtV0tv4zYQvhvwf5hqD5JaR9nt0akXKIpsD213F92iQBEHMi1RazYSpZJUEqPtf+8MSUcP27GzaA6OxHl9881wSAVB8IuQomIl6Av+2CiutaglNExprqCoFfwkfmA5FKLkGqLkTmQsT3W2gUvwL022hsvpxL/lqu1EVZ13L3pbxcl0Mp38qFhVMQVCA4OfhW5At2vNzXw6AfzTiAP/zRfATF3BPxBGoV38GsI4dDpWYnW0UUJ+Ri10v65LfJBtteaKAn2yMoyiOOR1uy75xV9tbXgOD8JsYLUMVsBkjg/LFXCdsYbrBD5ZR85qjT/TianvuETJe+vZSRQ3rZLoimkoypqZSyFNQumYfYWPW7Op5XRSWunDptYcGVXaAC95xaUhLsy2QZ7KcousuGSQrSAIppNCYbZpWrTokacpiKqplUHosjbMYL201yEXSIaXfy+3xMJ0kvPCVTQy/NHMibMYLt4CwfGkY5yPpIFOh53g+L3y6YDZcDB1c1Hye15aB4mFSD4aWEBqvSgbKPbLib4TTfqgI7/gXTWJxZRSMBINkKZIxDloScpZBXXRg9VPQJ/EV7cGBTe3R9A+bLD1cVnAd1ByGaFC7GF464Q1DZd5NEwo7nSOMYC2XdqFkLnNWtY5n8GGs9zl3uX8h+BlDpii2lo2jnYSFslvhxX5Wc0wYtYqLZCdbUeIKFBbSG2YzLiPS377+aEOCew+GSnfvL6dueqQ0K/AYuGwdy7ob2uhk063TtMlQ3bRsbSigza2sZ/IsfqOnbjPHTIwJm4GKGJtiS2EOwFL/L6WvMfmr11HOwZzgSwZD8nyi8kqQzvKzQvL5YA+3ICnKfTV9mjc+nO5D8viM7ZOLdHO7OnpOOc+rtUa9N0Tkh1/96xs+Uv5e4cprCJSh/vYtph1fn+FrYhd6Y07uiS6GBcq7pikxqUIgG5pn8kYN9y3J2j0a/Lmza3LJiuZ1rtd7o0pwzTFY86kaaR5Wcygmyy9ACRKNKIk6WhZ4PJrCrBzuNvRJO07cePC27iJ4fzGo+pk6NFJbpz27VCOnGSJ0Lph2ARj4x6ubxbwZijkJdlSU4RX4RzgFTYP8prVlR0QkbInG049zQoe7zs+noLtuiFo+ArDLGV4AOAJkJofsFnjNL/r89wbqWOqHZDhZPXM+bBvF88UQDGBbfo7tf61UrWKglZiHBwBeGhff3gX9Fw+V6wnsqPw8Aa0FqlLhLbxCKszDs4wdmdx3/yAEl2N3HH61Pu90GMOcbdwvCqMauqy2dsCwyoOz82ucX5T7biyxyr1gmodq5jhqhKSUc0oweCI92FucfiS/TQ+sfvrvePf2o9uAHtF8CU8vwzBqTKs2+JgGf6nEWRBLJcvJkw+mhPePfgdfX+HOETsKJlBaOyjoceAHgN6IhT299/kM8dT5NHMKEwcf9lsDL60CcIw+bMWMkLw8XlDrcsyOxfsiV53fRQcajE7APZmJd1kdgUR5/SKv9SNm7I7kmC5n8qB88FekZC0KN4j/GDi9mOr1zoEfL7XQK9wzGzpU48rkfWM1Xa+18NhEhIC5xhvFyEfvV937/OjVbcfeZFVig9Oavz+2xPzx4w3plfGw0PeQcGk6HvTX92nk/8AqENGEw==', 'eval_inner.py': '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', 'schema.py': 'eNqNVG1u00AQ/R8pdxjMH0eAW/HTUlAjFCQkBFXafyWyFnuWmm52rd0NIgqWOAQX6RU4Cidh9sOx06ShjiXH4zdv3ozfOEmS8Wj+nYkFmrWwYMpbXDH4++s32FsEY5msmK5Ao11rCXbTIHClgQkBSGlrZjFrNpSn68aabDxKHCPXagUVs6wUzBg0UK8apW0fegm8RlFFJNHW8msHmsnNeOR+Fzv4eOQv8PYWy7sgNR+PgA7JVpiTTh1uG1euyuGLUiJE8EeDpXUx4oUpfFQSwxNW2jUTh3GrBGomS+LlQjELP/3DPYxUNpSlqGs4RCvkUBQULYrUoOCTKNIdNEq7Ng5+Obu6SqDm4CBZUAwoDELybvb+Q9LnNExbl3LDk5ttIGiXsPV5rvE2WfbgjrBrGGrjZHrRAx073ow1Dcoq5UmXMd3uEbTJ5JA9DO3p3AEfmcPNM32UeTf2p5NTyvTP/XY//Si5f18nudLtDthOhhTR+gnQ+cJfsm+qlqnPnzzm1H6nYlnLzF1RVwOvGotNwWsx9G/pDG5yELWxNwO3L8kFfmNS8hijQMFpmEpvpg4Z1aLWSgdX7lkW4DlNwbphXF3PL4EzKlqRz4HsXXXmvWi0alDbTe/l4M1gZXj1Bmpp84PBmPUqLTsbu29DSbgw9dDN5EQFqywT/ykgUKZPpDOl0tjT+fXNj6yIGxTQGZ1DGmA6hfMHDon1z7Pzw6YHq3s2oBl+CWgwK6Y3vRx6MYMKopYYl/uavBHXOtqkzeN9qNGebfsabXRJfD0AqW877pj/n2evObl4+UjrD/r0SvpNAJgvFp8WnQKfsbdUx17yKUrqOy0nR1bqs4y75OEE+AcnCfRs'}
CALL_FUNC = 'eval_outputs'
CALL_ARGS = ['__DESKTOP_DIR__']
INIT_MAP = [('board.kicad_pcb', '/home/user/Desktop/board.kicad_pcb')]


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
        if isinstance(result.get("pass"), bool):
            return result["pass"]
        if isinstance(result.get("passed"), bool):
            return result["passed"]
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
    io_state = _push_utf8_text_io()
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
        _pop_utf8_text_io(io_state)
        shutil.rmtree(root, ignore_errors=True)
if __name__ == "__main__":
    print("True" if _run() else "False")
