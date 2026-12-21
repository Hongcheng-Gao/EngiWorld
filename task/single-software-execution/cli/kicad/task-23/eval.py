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
    "eNqFkk1PwzAMhu9I/Acrp/VSpR+b4EgZcAIhTeMaZa3pomVJlWRM+/ekXULLxITUg/3afvwm6Wwnat6wrt7c3gDMvtBYoRXk"
    "NC9pRu+SQW1RoeFOGyC+UeGRXOgszpH7lP4qyj72mduKeqfQWsjSRRJEiS2vT8whN43RnQWlh9IZ0PEO/caHMgAlP/ktYZQC"
    "eU4fDwSsaBWXkVhkQKo/9LIE8tS06EvOEjhYNJNNFt2hC52dvw2n2Z7bHauld8ZVjUDTLKK4lPrIrJYNmqFrY4QnWyYU+9Ta"
    "dUYod3EUhQ68YzJm3ud6VbHl+0TLg/Y60QogL2/LieAP8lGtVyQ6b/eonA8cNw7mkM8TmKFqoAjxUTRu2/vvk+EKw80lwUhy"
    "jbSIpPIc/0fKr5EKOnoa4kiagKoJqOhB53/IMIP1D4pCJC0ozOk4PT7t1GeP8d832o7DPA=="
)
INIT_MAP = []


# Standalone evaluator bundle used on the task VM.
ROUTE_COVERAGE_SOURCE = r'''from collections import Counter
from math import gcd


def route_coverage(segments, net_names):
    """Keep physical track coverage, including gaps, overlaps, net, copper layer and width."""
    changes = Counter()
    for x1, y1, x2, y2, net_id, layer, width in segments:
        # The board parser returns 0.0001 mm coordinates. Use its exact integer grid.
        start = (round(x1 * 10000), round(y1 * 10000))
        end = (round(x2 * 10000), round(y2 * 10000))
        (ax, ay), (bx, by) = sorted((start, end))
        net = net_names.get(net_id, net_id)
        dx, dy = bx - ax, by - ay
        divisor = gcd(dx, dy)
        if divisor == 0:
            changes[("point", net, layer, width, ax, ay)] += 1
            continue
        dx, dy = dx // divisor, dy // divisor
        # The normal projection identifies the line. The parallel projection orders endpoints.
        line = (net, layer, width, dx, dy, dx * ay - dy * ax)
        changes[(line, dx * ax + dy * ay)] += 1
        changes[(line, dx * bx + dy * by)] -= 1
    # A collinear subdivision adds a start and an end at precisely the same point.
    return {where: delta for where, delta in changes.items() if delta}
'''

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
    (root / "common" / "route_coverage.py").write_text(ROUTE_COVERAGE_SOURCE, encoding="utf-8")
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
