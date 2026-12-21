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
    "eNrtVltv2jAUfp+0/2D5iVQicm7A+tZCb1LHGGV9tdzEBIvcZJut9Nfv5EaMaNep6zpNmxQR+/Px+c7lw3FvLUIW0SK8e/8O"
    "od5XLpXIM+QS1ycOGVkVGvOMS6ZziTAYZvwbNvEE9fRKhOuMK4Uce2ChXsJjFm6p5kxGMi8UynKr3lKwgoObE79xkbAtUJZD"
    "mBCEz+3xBiMl4owlVgN7DsKnj+GDEr8RyfoGo40q/dZTFUrOM7yzG5Z+9+zOH7PzPyB8FsUcqLSqLaulOlLF9aYoE4iozmnK"
    "1JqGCSTIspAjYpPAaVLMuEaQCe5mEP/FdGIALsK347EBeAjfXF3QEwPya+jUgAKEJ9MxnZ4tGnCZ57qQItMIz1i4ZjGnn89n"
    "x9fw0/dcOrwfpimdEXuUprhJsip4U+c2cQYREXjaeQE941JvEZ7zJZccMsQIf3FwZUpQP7AMR3VhAeHLJQ+1KsOCiHpKPHBI"
    "3bFMfRDbCSzLOmS6ZcmmZLkatyx7JOfs7qUULEIYQldphCRsrrz3fdQvd9UO7BFsGrR0qlUhvGZMaV6NPkLDywjM9u1RuIcU"
    "5HUZvEOGl+fQKW6Pwz/kcF/M0ere+BcZip1zJRQcKnRxuTie05N7wRI6uZoSl/j02rMHoN2JU71mQ3vgwvsyl+IBOs+S5+Xs"
    "uT+W87yTs/f75OyQdUvjva6e9Upu6CpPOAqFhJOobpdnjxxTd4PmRI6kSBJwNTK6d1R37+hndOE+QfjLfH9WI6NnNOL+18gj"
    "Pes+Tf+ARnz/GY14b6GRyXT2d2nEvKu8jUoOGGulQJ95w19pyeomNGMpN+5mT+hgZ0UXn2Y7dMV0uEIc7osQXEB2J0mYZxn0"
    "gkKy0A/zihjsCpGKjJqNcYN2ZVkmu+WqbByXKSg5ZkW1t0PupABW+k1EegVLXlffPNnGcHvvFaUU7rcglrKgMAjMURBYzWoQ"
    "WGapYknrD7/STOpmN8+i3aamOt0lGbA2DFKlB893S6tIug=="
)
INIT_MAP = [('pad_rules.csv', '/home/user/Desktop/pad_rules.csv')]


# Standalone evaluator bundle used on the task VM.
SVG_PLOT_SOURCE = r'''import re
import xml.etree.ElementTree as ET

_SVG = "{http://www.w3.org/2000/svg}"
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_PATH_TOKEN = re.compile(r"[MLZ]|" + _NUMBER)

def _attributes(attributes):
    values = dict(attributes)
    if "style" in values:
        values["style"] = ";".join(part.strip() for part in values["style"].split(";"))
    return tuple(sorted(values.items()))


def _plot_signature(data):
    """Read the line paths and circles in a native, board-cropped KiCad plot."""
    root = ET.fromstring(data)
    if root.tag != _SVG + "svg":
        raise ValueError("not an SVG")
    attrs = dict(root.attrib)
    width, height = (float(attrs.pop(key).removesuffix("mm")) for key in ("width", "height"))
    if not all(root.attrib[key].endswith("mm") for key in ("width", "height")):
        raise ValueError("unexpected units")
    if list(map(float, attrs.pop("viewBox").split())) != [0, 0, width, height]:
        raise ValueError("unexpected plot scale")
    groups = []
    coords = []
    for group in root:
        if group.tag in (_SVG + "title", _SVG + "desc") and not len(group) and not group.attrib:
            groups.append((group.tag, (group.text or "").strip(), ()))
            continue
        if group.tag != _SVG + "g" or not set(group.attrib).issubset({"style", "transform"}):
            raise ValueError("unsupported plot group")
        shapes = []
        for shape in group:
            attrib = dict(shape.attrib)
            if len(shape):
                raise ValueError("unsupported nested shape")
            if shape.tag == _SVG + "path":
                d = attrib.pop("d")
                if _PATH_TOKEN.sub("", d).strip(" ,\r\n\t"):
                    raise ValueError("unsupported path command")
                tokens = _PATH_TOKEN.findall(d)
                if len(tokens) < 3 or tokens[0] != "M" or tokens[1] == "L" or tokens.count("M") != 1:
                    raise ValueError("expected a single absolute path")
                closed = tokens[-1] == "Z"
                tokens = tokens[1:-1] if closed else tokens[1:]
                # KiCad uses explicit L or implicit line-to after the first pair.
                pairs = []
                i = 0
                while i < len(tokens):
                    if tokens[i] == "L":
                        i += 1
                    pairs.append((float(tokens[i]), float(tokens[i + 1])))
                    i += 2
                kind = "closed" if closed else "open"
            elif shape.tag == _SVG + "circle":
                pairs = [(float(attrib.pop("cx")), float(attrib.pop("cy")))]
                kind = "circle"
            else:
                raise ValueError("unsupported plot primitive")
            if not pairs or not set(attrib).issubset({"style", "r"}):
                raise ValueError("unsupported plot attributes")
            coords.extend(pairs)
            shapes.append((kind, _attributes(attrib), pairs))
        groups.append((group.tag, _attributes(group.attrib), shapes))
    origin = tuple(min(pt[i] for pt in coords) for i in (0, 1))
    signature = []
    for tag, style, shapes in groups:
        items = []
        for kind, props, pairs in shapes:
            points = tuple((round(x - origin[0], 4), round(y - origin[1], 4)) for x, y in pairs)
            items.append((kind, props, points))
        # A native plot may enumerate same-ink primitives in a different order.
        # Keep paint groups, different styles and their drawing order intact.
        paints = {tuple((k, v) for k, v in props if k == "style") for _, props, _ in items}
        if len(paints) == 1:
            items.sort()
        signature.append((tag, style, items))
    return attrs, signature, (width, height), origin

def _same_board_plot(actual, expected):
    try:
        a, shapes_a, page_a, origin_a = _plot_signature(actual)
        b, shapes_b, page_b, origin_b = _plot_signature(expected)
    except (ET.ParseError, KeyError, TypeError, ValueError, IndexError):
        return False
    # KiCad 10.0 patch releases differ in whether board cropping includes
    # the Edge.Cuts stroke. Permit only a small framing shift at unit scale.
    return (a == b and shapes_a == shapes_b
            and all(abs(x - y) <= 0.13 for x, y in zip(page_a, page_b))
            and all(abs(x - y) <= 0.065 for x, y in zip(origin_a, origin_b))
            and all(abs((x - y) - (w - h) / 2) <= (0.013 if w != h else 0.0001)
                    for x, y, w, h in zip(origin_a, origin_b, page_a, page_b)))
'''


def _decode(payload: str) -> bytes:
    return zlib.decompress(base64.b64decode(payload.encode("ascii")))


def _materialize_bundle(root: Path) -> None:
    for rel, payload in BUNDLE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_decode(payload))
    (root / "common" / "svg_plot.py").write_text(SVG_PLOT_SOURCE, encoding="utf-8")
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
