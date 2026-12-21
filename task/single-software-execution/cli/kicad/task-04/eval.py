from __future__ import annotations

import base64
import importlib.util
import os
import shutil
import zlib
from pathlib import Path


DESKTOP = Path('/home/user/Desktop')
KICAD_CLI_PATH = "/usr/bin/kicad-cli"

BUNDLE = {'common/__init__.py': 'eNoDAAAAAAE=', 'common/native_kicad.py': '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', 'common/sexp.py': 'eNqtV0tv4zYQvhvwf5hqD5JaR9nt0akXKIpsD213F92iQBEHMi1RazYSpZJUEqPtf+8MSUcP27GzaA6OxHl9881wSAVB8IuQomIl6Av+2CiutaglNExprqCoFfwkfmA5FKLkGqLkTmQsT3W2gUvwL022hsvpxL/lqu1EVZ13L3pbxcl0Mp38qFhVMQVCA4OfhW5At2vNzXw6AfzTiAP/zRfATF3BPxBGoV38GsI4dDpWYnW0UUJ+Ri10v65LfJBtteaKAn2yMoyiOOR1uy75xV9tbXgOD8JsYLUMVsBkjg/LFXCdsYbrBD5ZR85qjT/TianvuETJe+vZSRQ3rZLoimkoypqZSyFNQumYfYWPW7Op5XRSWunDptYcGVXaAC95xaUhLsy2QZ7KcousuGSQrSAIppNCYbZpWrTokacpiKqplUHosjbMYL201yEXSIaXfy+3xMJ0kvPCVTQy/NHMibMYLt4CwfGkY5yPpIFOh53g+L3y6YDZcDB1c1Hye15aB4mFSD4aWEBqvSgbKPbLib4TTfqgI7/gXTWJxZRSMBINkKZIxDloScpZBXXRg9VPQJ/EV7cGBTe3R9A+bLD1cVnAd1ByGaFC7GF464Q1DZd5NEwo7nSOMYC2XdqFkLnNWtY5n8GGs9zl3uX8h+BlDpii2lo2jnYSFslvhxX5Wc0wYtYqLZCdbUeIKFBbSG2YzLiPS377+aEOCew+GSnfvL6dueqQ0K/AYuGwdy7ob2uhk063TtMlQ3bRsbSigza2sZ/IsfqOnbjPHTIwJm4GKGJtiS2EOwFL/L6WvMfmr11HOwZzgSwZD8nyi8kqQzvKzQvL5YA+3ICnKfTV9mjc+nO5D8viM7ZOLdHO7OnpOOc+rtUa9N0Tkh1/96xs+Uv5e4cprCJSh/vYtph1fn+FrYhd6Y07uiS6GBcq7pikxqUIgG5pn8kYN9y3J2j0a/Lmza3LJiuZ1rtd7o0pwzTFY86kaaR5Wcygmyy9ACRKNKIk6WhZ4PJrCrBzuNvRJO07cePC27iJ4fzGo+pk6NFJbpz27VCOnGSJ0Lph2ARj4x6ubxbwZijkJdlSU4RX4RzgFTYP8prVlR0QkbInG049zQoe7zs+noLtuiFo+ArDLGV4AOAJkJofsFnjNL/r89wbqWOqHZDhZPXM+bBvF88UQDGBbfo7tf61UrWKglZiHBwBeGhff3gX9Fw+V6wnsqPw8Aa0FqlLhLbxCKszDs4wdmdx3/yAEl2N3HH61Pu90GMOcbdwvCqMauqy2dsCwyoOz82ucX5T7biyxyr1gmodq5jhqhKSUc0oweCI92FucfiS/TQ+sfvrvePf2o9uAHtF8CU8vwzBqTKs2+JgGf6nEWRBLJcvJkw+mhPePfgdfX+HOETsKJlBaOyjoceAHgN6IhT299/kM8dT5NHMKEwcf9lsDL60CcIw+bMWMkLw8XlDrcsyOxfsiV53fRQcajE7APZmJd1kdgUR5/SKv9SNm7I7kmC5n8qB88FekZC0KN4j/GDi9mOr1zoEfL7XQK9wzGzpU48rkfWM1Xa+18NhEhIC5xhvFyEfvV937/OjVbcfeZFVig9Oavz+2xPzx4w3plfGw0PeQcGk6HvTX92nk/8AqENGEw==', 'eval_inner.py': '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', 'schema.py': 'eNqNVG1u00AQ/R8pdxjMH0eAW/HTUlAjFCQkBFXafyWyFnuWmm52rd0NIgqWOAQX6RU4Cidh9sOx06ShjiXH4zdv3ozfOEmS8Wj+nYkFmrWwYMpbXDH4++s32FsEY5msmK5Ao11rCXbTIHClgQkBSGlrZjFrNpSn68aabDxKHCPXagUVs6wUzBg0UK8apW0fegm8RlFFJNHW8msHmsnNeOR+Fzv4eOQv8PYWy7sgNR+PgA7JVpiTTh1uG1euyuGLUiJE8EeDpXUx4oUpfFQSwxNW2jUTh3GrBGomS+LlQjELP/3DPYxUNpSlqGs4RCvkUBQULYrUoOCTKNIdNEq7Ng5+Obu6SqDm4CBZUAwoDELybvb+Q9LnNExbl3LDk5ttIGiXsPV5rvE2WfbgjrBrGGrjZHrRAx073ow1Dcoq5UmXMd3uEbTJ5JA9DO3p3AEfmcPNM32UeTf2p5NTyvTP/XY//Si5f18nudLtDthOhhTR+gnQ+cJfsm+qlqnPnzzm1H6nYlnLzF1RVwOvGotNwWsx9G/pDG5yELWxNwO3L8kFfmNS8hijQMFpmEpvpg4Z1aLWSgdX7lkW4DlNwbphXF3PL4EzKlqRz4HsXXXmvWi0alDbTe/l4M1gZXj1Bmpp84PBmPUqLTsbu29DSbgw9dDN5EQFqywT/ykgUKZPpDOl0tjT+fXNj6yIGxTQGZ1DGmA6hfMHDon1z7Pzw6YHq3s2oBl+CWgwK6Y3vRx6MYMKopYYl/uavBHXOtqkzeN9qNGebfsabXRJfD0AqW877pj/n2evObl4+UjrD/r0SvpNAJgvFp8WnQKfsbdUx17yKUrqOy0nR1bqs4y75OEE+AcnCfRs'}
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
        if "pass" in result:
            return bool(result["pass"])
        passed = result.get("passed")
        if isinstance(passed, bool):
            return passed
        if isinstance(passed, int):
            return not result.get("error") and passed > 0 and passed == result.get("total")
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


def _call_inner(root: Path):
    module = _load_module(root)
    func = getattr(module, CALL_FUNC)
    args = [_resolve_arg(arg) for arg in CALL_ARGS]
    return func(*args)


def _apply_runtime_env() -> None:
    os.environ["KICAD_CLI"] = KICAD_CLI_PATH


def _run() -> bool:
    import uuid

    runtime_base = Path(__file__).resolve().parent / "_runtime"
    runtime_base.mkdir(parents=True, exist_ok=True)
    root = runtime_base / ("engiworld_eval_" + uuid.uuid4().hex)
    root.mkdir(parents=True, exist_ok=False)
    try:
        _materialize_bundle(root)
        _apply_runtime_env()
        return _is_pass(_call_inner(root))
    except Exception:
        return False
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    print("True" if _run() else "False")
