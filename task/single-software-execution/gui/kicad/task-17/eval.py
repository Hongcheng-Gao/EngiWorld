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
