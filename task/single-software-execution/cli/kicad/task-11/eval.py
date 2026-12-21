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
    "eNqllEtPAyEUhfcm/ocbVp1NQ5kZo0utj7hxY+KW4Mx1JEWYALXRX++dV8Vak6YmLODAfJx7gJmtdKVq2VbPpycAs3f0QTsL"
    "gouCL/h51qsNWvQqOg+MFlrcsB1dTt+xizn/MWm6Po3iq65WFkOAxfwsG0WDjao+ZETla+/aANb1UwOgVS3SjpfFCDTqg3YZ"
    "P+XAbufLNYOgG6vMRMwXwK726EUB7KZukKZiYLAO6JOdAsZ1O65sKY3o5JsKK1kZcqZshcDniwmljHEbGZyp0fernr0mcpDa"
    "yhfnYuu1jTulWIxAjtn3iHw+LZeJIIDdPVwnQg7s8f5OXiZSMUhXiVQOUk8aa2ne0EbqROVpH04tgxnaGvKxv9F1fO1K6gZ9"
    "qmOY2egty/ah8gRV/g/VuSoTV+UBKPG3qzJx9Q8UuRJJVuKQAvM/XYkkq8NRwyvUiu4ZHW45pBz0Z3cFi6622mtjaCC2lDA9"
    "heHm7ySfssojWeI3SxzrK9/DOtZXsU2s8dJjtY2fwxT+OYezJO/vf0B6IB2G2hfZfE0x"
)
INIT_MAP = [('jlc_2layer.yaml', '/home/user/Desktop/jlc_2layer.yaml')]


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
