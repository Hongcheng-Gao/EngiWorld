from __future__ import annotations



import base64

import importlib.util

import shutil

import tempfile

import zlib

from pathlib import Path





DESKTOP = Path('C:\\Users\\user\\Desktop')

BUNDLE = {'_shared/build_native_task.py': 'eNqdVE2PmzAUvCPxHyxOoLKptKcqEr01x1UPvbWV5cUP4gZs9PzcZv99/cFXVnvILocoNjPzZgZDh2ZknHeOHALnTI2TQWJCa0OClNE2z/Js3v1jjV4X9uxIDXnWBYVJ0HlQzwv9u18GXp5J6BiCBeIk7IVLhbZc/h0jrmIPXxm5aYCfYVnHzd/HPGP+UlpRgLKGLSz2mRVxu1MDFAnWvwXq0TgtOaGj84xT3ap4gKuyZMtqnhSuFOmAIyFAuSCrldvfyexveMvA8eJ/y0kgaLLND3RQsyjFzSUuq32Yu+EI/tHpdUw987f6WzO9cO0f5l+InZXWOGwhtV8zCZZ2T+LJaDiuif0pYAn+VmoUygI7ec0nQ6fQ9jdEg/OA2V/QP6QYd2ea6wzOH2e1ZLTaYlktJns2dBMtnMNdmOcXAnubJiDekyXgb5uOCghC8ihfVjcnnYx/j/aWtn59BEHimFy9LvsjNUXOP1QEs5Wgv7OTbsF1gpZA8vD67hpa7EjV0ms3MeM73UROGklwpXLrNgw+SDdOyWHtD6v0Ys2jF9I2fHiEbZVqTmKwULFPrPili3rjg26NVLpvCkfdw5fllp/7H6CvhhI=', '_shared/native_altium.py': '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', 'eval_inner.py': 'eNq1WEtv4zYQvutXMOpFAhwnu+jJgBdogxRboIeg3VtgEIxE2+rKlEpSecD1f+8MHyJlyY7TornEJGe+mflmOKS4ls2OULrudCc5paTatY3UhAnRaKarRqgkcXN/qkb43+pNJWtULZq65oUR9Lp3TSc0l3a9ZXpbV09+7QGGSfL1/vd7sjSDDGxXNVjO55Krpn7mWT5vmeRCJ2BkjvrzSigudXY7I0rLDLWdCLkhKVVb+F2meZ5YkwL8fuaU1brqdt4wf9WSFZqqYkuLBuYEqCtCfiCi+YstyP2Pt5+TJCn5moR1+p2/ZThakLIqdE6uv6AHi4TAn+RAmSC4PN9wnaUQpuTrNCeNJGkagzHJnmp+jIQ/BlB7M8A/j7WYgJ8FqWdWd3wgZGdiGVjbQSgDKT8Xy6GTOw55U6n1MQvy0dqM7A+50zu4GDlYpU2n206rzP6nZSWPggwLPvWRaEi+kWVCUcw8SEZqkGwQq5RuJEU2mHyb/3H39bdff06NViUq7dVMiYGCmcMKS3EElSK4Qmyp1UDXFc1mBLCRUM4l1bLT2/RdFyQ31bYkeyBNIZW/sFrxGUlDHDCJZRxFD0Qa/9dQjLoPfs5fwZDK8kWfJQv/CD4w2IzpCgytU/7awg7kpaOKYLRkVylVic2C7D3cIY1gTL1ZNGtby7dgxpAWdglEqjCm6T2U9bTnPcDmA+pD5gPGxQA+QKvKXwveanJv/kFbIkzh3DscdgJ3KNENxK6QTk+mSzLwCCDnKTQ8QMdQgPg40URysobOgL9AdJLjld8ol8NMIpRdSxEfEBS4x8sMlI0a/J+BDjRoVHadOus9z+eV5jsoOaxFK/aFfMp7UHDtUkwfxTlImPGuvpMfE43LBdlCSkGvrgqmeWAAHVGQKA95MluRafDyHcvDOrjENmhcUCjRIQTdYirPtmO/WzSHZLTjPoC4OYH3r8AmkYBpBYfIwFBOrpZm9iig863O9eJr04v7jIQcACAptkxsoBd2wrfF+g2watNk7P72B8L56kDv/rPD/5ePtmUzCadz3yqi7ThRKhhSfBcZpAN1VybEWOQIwQqtPD81F1nkgdH+dOlJxV+hj0PQgOzCiCjCqjSJJibRM7KBQ3Ef2Tq7sYMcmIyUHm9Xlra+ZfXxTdDlm1YIqOjw3nJ8nYup6UWfmOLkBJdB6oUJfSQ1kZRwJq9NZq/ioIJ3TgKdBAl0YLh2MiWiEdcuA+NinSpUaHJgOUrB6VSEk1zoSnQ8GTBEza0SSxdHj/ElcxWzHuRgcEIMuQxyODqFZyOCzcXr0rS2gadm2lSI/QWF0V+8Z/6+PQuXanOoGXNGfuXJd8Me+zByIHg3ckLAwtAr8Acn0R3sQRF7OfnbTEUE5MdFEa2Z6zxC5d7T0cKEzx/gY1h1vmqoEfSZcVSBZz3oUVo4XJkneQxlHhE+tHJh3e+N/gHvyTumiy20orjHHBa26wRLV/Iws3t2PzQIC5duBp9I13ssKxB+nIhR4/FfBq4AxgU0jrjfcGPeJgsheHMhe71xskcQoGD6UDsi9aM8XRLvmbAmC/+iCLORkHErNdGeK5r0hKIvppE7UVlNujtZXfmFPJoPpnBhN1ea3gf4PB93k+sJvgdnkIEccnjig6o/7AV/IVG7Y2WJ36rHzO0N8lGwE7ceb818XqOtb9IVul8ptrz4btcew/uGO+T81/vg6t6aS4fecvcMQNwnffQ88q2puWSi4DcPzQuXN3e245GuLZm28aD+6DLTiPotxmF1TRqQlOPjVoFzO4Z3kRJG8IFRD++CFmWVTBCT4O2OYsFQSpZw8aQUkShNbar8q57cQCKUO4hZCwz5qflPctNhRA84kv4dpp1Duihza1n8iuEk5AZPMBA0MCiqnDJQ3dXmuz1+H0KBefT2YURbWQE6PjDOy27XqszqYp9ELpafZ4QLhS+UTBVVtTSPKrnVxVdC/lrp7Bbr0yr6ZysokdyeJvDF+Q/Evrp0', 'ground_truth/resistor_library.SCHLIB': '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'}

CALL_FUNC = 'eval_outputs'

CALL_ARGS = ['__DESKTOP_DIR__']

INIT_MAP = [('harness_parts.SCHLIB', 'C:\\Users\\user\\Desktop/harness_parts.SCHLIB')]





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

    import uuid



    runtime_base = Path(__file__).resolve().parent / "_runtime"

    runtime_base.mkdir(parents=True, exist_ok=True)

    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)

    root.mkdir(parents=True, exist_ok=False)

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

        shutil.rmtree(root, ignore_errors=True)

if __name__ == "__main__":

    print("True" if _run() else "False")

