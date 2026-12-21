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
INIT_MAP = [('analog_region.yaml', '/home/user/Desktop/analog_region.yaml'), ('board.kicad_pcb', '/home/user/Desktop/board.kicad_pcb')]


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
