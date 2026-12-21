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

BUNDLE = {'eval_inner.py': 'eNqlWW1v2zgS/u5fMVA/REpl13a22ZzRFNvrpsAderdF012gmzMERqJsNbKkUnIS1+v/fjN8kagXNz2cgcQWOZzXZzjkyHGcq3uWblmVC4jxr2LlXfDn2UUgWJSwNCh3mw2vxC6I0/yBi8lo9HbNw7sSqjWrgEGc4leUlHfwwEoow21aVDyCh6Raw/k4ztMIFCcwnBYg8opVSbYaVWsOG16u4XYH51OI+EpwXgIT+TaLgGY/A3tMStglPI1wAoo8ySoI03wbwYZV4RrZEOEoF8kqyVAMSU4yqPKUC5aF3AeGvM5JR5QZVvB5HPFC8LJM8oxkcaAnnlVo2+8lW/HFaAT4KXbVOs+Ao3smxQ7G4/z2C7wqWLV+UeUv8m1VbKsJjr0eOY4zikW+gSCIt9VW8CCAZFPkAh2UZdJYFDUamTGxKpgouXn+UuaZ+Y02rc3vvFRcwzxNeSh5GLZv0UEVF2o+YhULU1aWvJ6vh3yIyXWj0ej6w9VbuIS9tM0pt7dVnqdBxjbcWYD6OO9kjH/FaDq+ohM8DmIW8iAkiZry5/nUlz+ewdk5JFnGETcigecw+xugY/BRYFxKyGMi+LplEUrGX8/h/OKnhvE9F1WH8cwwnkHIyURcM5+enp1rtQ0aWbZKeYCAwZXn08nU78xj+GuzcHr6UhNskiwokgpXFtXaUCCBmeePBbqaR0RUmvlzf3RAD/5Se3Uk/4PMhI+83KbVQi4nby6grIQCEIUkWsAtOloObMqVmh3gdR3mgr9lIlKcQplkC0gRteg7GUQ34jFDWRQQTNfdJU16Cqw4BSyK3JKnsS/18LV8n8T6cHoa3D14ijl9iHCipExYUfAsci1z3B4HTwv6pRB5gXHbNWLTNFCEUrolQ3BMhkza71ryPJmRuMwNJ2qh3HlCRJKt1lGBFWYUbkzksCMSZ5MpJLFi1qgHPC05BXtksQqiJKyOsNk7UgjCQHKy5PrgKJ5mrpHi11zMx1H2IOk+nCiI7JvlxgfIEt0sB/D70ONifYa8dTg0VgmMJhddo9Ikww3iEm6csQOn8PPFcvQ9houWBhsm7nCt8+HN9bVDvq1DJ53qvHvzj/dOa4UUZ6AVOwA3e2JyWELthldn8wM9kL2ONxpcaZQ9Mk2MdQbC/oS0Ozka+RNS8uSAARl2buy4Mri0S3YDvpjM4oP340pqBDn/yZzJF6xZrqRHSI8oQIHc/wMsHi7VEx0kvSfLGKnYrNL8FjWgfdIaDbcCI0zbwr/zjNtDwQorZ0Fx0luFsvR+w2hwb0Ek4FmJhcq18JHlWZqHWEE1M1+u89u8a2qCgNYD6zMp0gZMo+Te0UWGiBDl0hp8vFniA9UW/XAM8U6RpzspvJTZVrleOzuM30w0tGivRdT4YEDLAb9JMnmKwd0nk2FCdYXjA8/CPMLydulsq3h8QSNC5KK8dJJVRtsF7m8lxOtFK70Ee6AEs4cNjFAuzk6wMCSF29YavYznB0WFTOgb6Rg6kFRznWeOt+j5LcwzPOlseWuiyu8IQopDkSZVR1LFVjhNVDfTZVcHOYneyZ2+NAoueQ400CWL2WLp0cKUqwEPXmNFl1kYO9fb20909tjTrAme93x26OflM/jt7/8EQkyCOIEtrmc6K1Cp25TLUrJhOzrDhTzi8tAYJ6KsBnhhvmFxn8BvWboDiTwIBWcVhxXP5blBhoplsM3IrMis6PFqo59CROCWyujxG4X6pckOOUeE9byC/nIxiPsul0vp52HSoXAfSUFV1v/nFPyhNPzhVDyejk9vZebDUwuW9wOwfPRh58M3OjulOas0LJeebz/PO89ny76m9h5szHI1d69PXm+sgybfEORtjh6FlgbrgKvYDCjSpXhCmZaHVgMe6jn6RzN4OCLH0+IJhFu4QpuiGjRKse8YFQ8Yddz98hbTqaTdQ1V1B/LqqOwf1nuVRI/IAa+hbnWnt1LnhePhtukNLkCN5ZpXMF0cTTDNtQcPulPhH01/lzn5GlUnjB0XIliC4fsDr/v8ikqWK3MfzyoxR4fTdii3PgwvVolIbrv80Rm2qnGnwaHENykz4AcNpGYRwglvhE8gQ++QNdBbwPAtFTzv/4dYc+bXexjtcvrnwZzbZOeCBzu3oLaCvoLqEhxi/Oj6Pgnz0pU/ZOMjK92GUokqDWWJ2fZdymYXK2wl3RCPm4+IixK/v0macamHaOpbfdCsL8TyjOJKb/VVdxznHcKfs3Ctow731DmgksWZ4HgH1cNVDngxVh0chEiyYSuuyuNHqVoJD3gUkh2hirovwEKR4/UWz+Kg0GIEqiuyzEY5oQ5ccvGlvKSZpLwnYCOhdT27R5ImFve2QTXRLVc3Z7m7O0kWW0Amtg89tvJsPMc1rrjHbIYxPFBSn57O0a00NlNjM3tsrsbmcqx7bkJur6QifaBr9aL5UK7IyVcw4+PZfDhHbvHccjfqLnmtHNheYnxKFDaIFAK/isqVFDVkZENG9j8UXBqMyK5T00hTt4XP402SIQ6AbfJsZQUa3hjQJNS5k9SqDYKOR40JRzuak00n6idmqqmYxw0X086jBNmWiIvZyw6CEntDp8AmPtQlkWLMs+2GC4RKyxztth3tQ2OEW8fPvUNVUgak9yV8EtYoyftC8uYoEP++zZ8QqcUmVMC+/ODRXWHyEXH2ODfI+4ZP3+ZHMUd+wn1AftHBc0eDO1yDkDrvi62Ne8ewwI+eBJuib/OhQBw5kjyDf3Gx4ipWOqCoGgVabjk5HtoFbmqy4TfO4/Ft/pBCtMXaGqITS8VlQzyidqwLmcSJncUsRW2jXc8YIt8QueLTC4lbqJzfWDlfqPTe6PSWjp1eSMdOL/pubES3QHLUjVS09ZpOt0WqaLzZLlBqri5I2yygDrWLN5XA6iWETJCr6q6iq7tpWmpeToh4wh8xmcvuYsNAlkqHJhUdXnWlT7E0OFkur2aYrnuz2u7haGWJy+g77MhPxI1YXbY56RaqKGXMrY5JraxpmlD+K8KbpngvO2Kx1FKJ0PMoWl8+8SSCqTjrXH1iZ1/PH0BfWF2kdU2DGGamG6RdSrSLo/bjLGpJNHS97upmN+N9omrufRjDD1dvb9o0y566+hZ+sqfFJ/R0sjycWOqe7CWfE5sPkXjG1Vl9ONaWd64iWaBuzNa8Pp95HXOstr7fsDWGdBr/fVP2eslBV4DGBm1CmwMaYSLRqGC9svAbzW0VLIpBFeSSg+4SDKrQcNAqSC54ziK4ds5dtjt9E9H+u4yeKzsv4VSvCbehDgd629G3QhX+8ylyHgv9Fkr1qijX8Mdi8jI+AF7vUmOXzdG2asMe1SsTeXJ9dNlt6e48uae6gdrsA1Vt+8BprGlevPgWx9cmLO13M317cAn89fkvUr5evZj8RCZQ9dImtLjYNuiTgn2+eUpZgyBCPC3wGgy1XxQth/cPueagJPcw1OJgK2rvHXqb5xu8ZdKA3qELQfdPqaxu9utSqyacqz/evA8+Xl3//v7TwsFKRq8YJ9F2U5RqkXnv4Xnm2EdFJFAvNZt6gHDTSl6q5m2RlxWeUeJkJQe0NlrhgWLUCNJi1DbOxKo0rWdqPZg3opM3YoUnp6z6QE/CjXgZiqQg4F6a99Qc/hyfXcBH9VL5WgMW1KvLid4JCoohiZHcXEe+vMVACv51mwg0hwpPq6wWE1s1re2G4QVN60kTptAYKtVxoNg0ttMUvRaWnsXaEMitNghkyyIIiGUQ6M6F4j/6L55QD0c='}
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
