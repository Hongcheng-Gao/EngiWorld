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
