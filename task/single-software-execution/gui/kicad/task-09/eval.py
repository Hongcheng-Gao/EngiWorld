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
INIT_MAP = [('unrouted.kicad_pcb', '/home/user/Desktop/unrouted.kicad_pcb')]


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
