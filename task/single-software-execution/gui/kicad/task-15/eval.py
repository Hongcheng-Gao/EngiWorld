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
INIT_MAP = [('NO_TEAR.txt', '/home/user/Desktop/NO_TEAR.txt'), ('board.kicad_pcb', '/home/user/Desktop/board.kicad_pcb')]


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
