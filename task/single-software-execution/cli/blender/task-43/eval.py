from __future__ import annotations

import base64
import importlib.util
import json
import subprocess
import shutil
import zlib
from pathlib import Path


DESKTOP = Path('/home/user/Desktop')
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
        if "all_passed" in result:
            return bool(result["all_passed"])
        score = result.get("score", result.get("total_score"))
        if isinstance(score, (int, float)):
            return float(score) == 1.0
    for attr in ("all_passed", "passed"):
        if hasattr(result, attr):
            value = getattr(result, attr)
            if isinstance(value, bool):
                return value
    for attr in ("score", "total_score"):
        if hasattr(result, attr):
            try:
                return float(getattr(result, attr)) == 1.0
            except Exception:
                pass
    return False


def _resolve_arg(spec: str):
    if spec == "__DESKTOP_DIR__":
        return str(DESKTOP)
    desktop_prefix = "/home/user/Desktop"
    if spec.startswith(desktop_prefix):
        rel = spec[len(desktop_prefix):].lstrip("/")
        return str(DESKTOP / rel) if rel else str(DESKTOP)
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
        if "all_passed" in result:
            return bool(result["all_passed"])
        score = result.get("score", result.get("total_score"))
        if isinstance(score, (int, float)):
            return float(score) == 1.0
    for attr in ("all_passed", "passed"):
        if hasattr(result, attr):
            value = getattr(result, attr)
            if isinstance(value, bool):
                return value
    for attr in ("score", "total_score"):
        if hasattr(result, attr):
            try:
                return float(getattr(result, attr)) == 1.0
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
    return False


def _run() -> bool:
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
