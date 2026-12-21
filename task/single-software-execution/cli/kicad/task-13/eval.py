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
