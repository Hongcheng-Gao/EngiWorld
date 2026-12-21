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
