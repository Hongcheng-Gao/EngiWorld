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
    # No result file means the checker never finished; that is a failure.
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
