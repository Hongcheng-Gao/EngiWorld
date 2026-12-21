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
# These public inputs are edited in place on the desktop. Preserve their
# starting state for checks that compare the submission to the original.
BUNDLE["init_file/board.kicad_pcb"] = (
    "eNq9Vttu20YQfS/Qf1jwySqwwt4veWudpkYBF0EC+JXYy6xMmKYEkmrqfn2HthTJSqQKlVGAtsjh7s7ZOefM8uqhSSHXqxTJ"
    "1Z/QD82yI4IJxThzM3K1gA76MC57UuGQDr5U+8F6O6Pyc1bNfvyBbF+25Gq8b9JDB8NA+NzgrBYWIT3VI4Q+98vVQLrl7GXK"
    "KqwAE/ysNku04QnXnW7xgZHqw/x6XZGhWXShnW3CkpPql+/ElSLVr3kB+GocKrIeoH9+9bLyAON6tRm5wm2Py/oxDA91ahFV"
    "6BIQNmea783oYCQIodo9YeLf/ni/FxCkuru+3gTKcjmu+qYbSXW97DpIU5k+Nt0NhAx9LeZaPT6+2wX4X0zVH1/C9R30I9LR"
    "VpsabLaOxQsjkQyv7TZXWEEc/ESqT1CgB4Rekep3Xj0PZYTq2d4an5v24fO0zHrdZFJFIRiwYKmLPlFto6PBekWtcknbbGPQ"
    "vJp9m+outOspzc37T7XaZnqV6EOIuzTKG5A6JOpZkFQzUNQ5ESkDE302HpzPe2kCTkH8432/ru+XLZDU9MjLdkNy7jguPTR/"
    "AwrKTn/4mPumbfGebVEMpPrpWRb4c4vUTnD2WduCMwkCF5pTo7mi2gdFY+SOWm8dhm0Izh+AE8fB8bmwF4DbKugrOKlSsVZS"
    "Y4ymWnFPnZWBWh1BWEgqSHcATh4FRy4E903lgEvmmKSFTZXTWDQvbabBeORUS+0SPwCnjoO7kNbDyjmrWdYhUGYzShtkpMHb"
    "QkuKWEapjPJhA+4/+1Wc51dzhl9FtZP3KccWFo2R0lHFwKFasdxRaU25Mz4pVcBr9m+O/ZrrINUrz4JIVpfiKYAyVBtvqY++"
    "0ClJiBazc3a+Z99YeV6qLDPXFDsLo9qxiB1MRexghTHLi3Q5ne1Z8saeZdxjhcDQVIylmidGfXaGGiuFUzoGpswx5d0u193Y"
    "dIsbRPlu/6GWc4E6u5XfVRjXeJ1W2M3uRBAnFWY8D9hbUFKlBCSeWRpNzhRMyNFFXmLOpxR2e7NNJE7IiyngwviMRw3DLG4q"
    "Ek+Rgk3Me5EFSHvA4FEC2ZY81PNG0y/kYc1OkfeCJEGKSSA/jJXJUUhcCAWbbZTcABImCntjuuwZdIkz6QLAUnEXsOtKjoXE"
    "JhyDlzTKNBkhWs3L5XSJjO00Yau3FnuA1jFRbO5ovaCN1l7guc7/H7pCdNlAZmh4C1SnVGiQslAh0XQRQkRlvaJr0ddt02Hy"
    "YQw9WoXhhatBl4nf3G/2vPtanBCO/fIBZ31p8nj//DGIwfFpBWRYtk2e7Q6aFJlwQVPJMtqdFfQLICpsoE56b2PUW7sfYvGv"
    "sdiLsWBhijTcUAEFDz3hUQzKeYp2Cko6/IbwJ7DYLRb+Jli0i45nR0FPbioSvzJB4AESfJQuAWdKH8HCX2O5nCOLHa0wjfIt"
    "EkXD8V9wUlBgzgXnsKdt6oLXPy9/gCg="
)
INIT_MAP = [('slots.csv', '/home/user/Desktop/slots.csv')]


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
