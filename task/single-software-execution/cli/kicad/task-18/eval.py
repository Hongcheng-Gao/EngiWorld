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
BUNDLE["init_file/ddr3.kicad_pcb"] = (
    "eNq1l11vmzAYhe8n7T9YXIWLINuYr961zdKbtspadbfIBSdFSSDCZG3262fzEUxjlMzbpNLiE3Mem/f1iTpZZwlN413y+vUL"
    "AJOfrORZkQMMMYEIhnatrljOSloVJbDExJy9W6q+AZPqLUvWOeMcIMe3wWTDVjQ5xBWjZVoWOw7ywm4e2dEdEzbXpLXY0INA"
    "ylsxgMCaO7d7C/BsldON3couAtaNTvel/pxt1s8W2HPp2wx5UjKWW8d5gfQdzJvr5pEIWN/SFROoijcz64+alXJW7XdyA2lc"
    "FfGW8nWcbMQGaZ4wAB3ooXaLOauAWPHd48zqBQys2ffneKFIbiM9KhKRElQETwpIEXwpYEUIpOAqQigFogiRFDxFQFAqvqog"
    "qQSqIhf80ArLoqh2ZZZXwFrQZE1XLL65u74S1zTy4+gj2m7je3oo9lX4gXC8gE643VrtW60r3Ba2e9NUvhAUdsOd6BFWVgdg"
    "PbElK5l4oxawXpBVz4RgGtiKT1NIobDlkiUVl+sTS5vw7BcTLx7Zaj9CB3m2bZ+SftDNXlJmsye34wwwc/pqCqGp6HCxer5N"
    "QSmeru2R44Epcu3WA4qhuDoi71pf/FlQXrH67kF0mVzEsIOGHKzlYCc0JvWNOSDd6HcEjTldtw8p2v2Yb6Y7QUOIq4P4xpDu"
    "VA4hRAchxpDupA8hng6CjSFdegwhvgZiXvcukIaMQMMw38cx44aQUAMxr8gxNoeQSAMx760uiZWvIk0ef58vru7FL3EeYYzI"
    "ByIik0UQe2eDmATnkxgfkzj6f0l8u3jpMNE/DOLPqTX9FMNEXP5fxzDWUQYh/IeckRB2dRxoTNFGMNEwzDeiDWBPg/CNEdr4"
    "9TUIYozQhm+gQWBjhDZ6w1OEebW1wRudEsz3oI9dBE8Z5qXQpy7SnHPzjtKELmerLauTp6KlbGuZ4SxPAYH17XuWVm8ygexP"
    "Udvmhj1m42DFqB6csXLHrEIHtlau68B2eMaMjJkh2LsR4daOz9h5o3a4t/OkHb7Ezh+1I72dL+3IJXbBqJ3f2wXSzr/ELhy1"
    "UyoRSruLShGN2WGlFJGwwxeVQnwtjPlhtVGO43N+aNSPqK1yHJ/z647EqoybU9v4QdCZeSImvP7h/n9zxRzWHSd+fgPcGUjh"
)
INIT_MAP = []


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
