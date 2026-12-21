#!/usr/bin/env python3
from __future__ import annotations

import ast
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def is_nonempty_file(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 0


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def valid_report(text: str) -> bool:
    fields = text.strip().split(",")
    if len(fields) != 2:
        return False
    try:
        values = [float(field) for field in fields]
    except ValueError:
        return False
    if not all(math.isfinite(value) for value in values):
        return False
    center, maximum = values
    return abs(center - 0.0737) <= 0.005 and abs(maximum - 0.0737) <= 0.005 and abs(center - maximum) <= 0.002


def vtk_files(root: Path) -> dict[Path, tuple[int, int]]:
    return {
        p: (p.stat().st_mtime_ns, p.stat().st_size)
        for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".pvd", ".vtu", ".pvtu"}
    }


def wrote_vtk(root: Path, before: dict[Path, tuple[int, int]]) -> bool:
    changed = {path for path, state in vtk_files(root).items() if before.get(path) != state}
    for path in changed:
        if path.suffix.lower() != ".pvd":
            continue
        try:
            xml = ET.parse(path).getroot()
            datasets = xml.findall("./Collection/DataSet")
            if xml.get("type") == "Collection" and datasets and all(
                (path.parent / node.attrib["file"]).resolve() in changed for node in datasets
            ):
                return True
        except (ET.ParseError, KeyError, OSError):
            continue
    return False


DIAGNOSIS_TOPICS = [
    ("bilinear", "inner", "dot", "scalar product", "内积", "双线性"),
    ("point", "coordinate", "evaluate at", "点值", "坐标"),
    ("summary", "report", "maximum", "nodal max", "汇总", "最大值"),
]


def diagnosis_covers_requirements(text: str) -> bool:
    """Check diagnosis.txt only against what the task asks for.

    The task requires at least 100 characters that address each failure: the
    bilinear form, the point evaluation and the missing summary output. The
    repairs themselves are verified by rerunning fixed.py, so the wording of the
    explanation (for example how it describes the commented point call) is not
    graded for technical claims the task does not state.
    """
    if len(text.strip()) < 100:
        return False
    lower = text.casefold()
    return all(any(term in lower for term in topic) for topic in DIAGNOSIS_TOPICS)


def check_task(root: Path) -> bool:
    required = ["fixed.py", "fixed_summary.txt", "diagnosis.txt"]
    for rel in required:
        if not is_nonempty_file(root / rel):
            return False

    script = root / "fixed.py"
    source = read_text(script)
    try:
        tree = ast.parse(source, filename=str(script))
    except SyntaxError:
        return False
    aliases = {
        alias.asname: alias.name
        for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names if alias.asname
    }

    def call_name(node):
        if isinstance(node, ast.Name):
            return aliases.get(node.id, node.id)
        return node.attr if isinstance(node, ast.Attribute) else None

    imports_dolfin = any(
        isinstance(node, ast.ImportFrom) and node.module in {"dolfin", "fenics"}
        or isinstance(node, ast.Import) and any(name.name in {"dolfin", "fenics"} for name in node.names)
        for node in ast.walk(tree)
    )
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    if not imports_dolfin or not any(call_name(call.func) == "solve" for call in calls):
        return False

    if not diagnosis_covers_requirements(read_text(root / "diagnosis.txt")):
        return False

    summary = root / "fixed_summary.txt"
    if not valid_report(read_text(summary)):
        return False
    before = vtk_files(root.resolve())
    original_report = summary.read_bytes()
    summary.unlink()
    try:
        completed = subprocess.run(
            [sys.executable, str(script.resolve())], cwd=root, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, timeout=120, check=False,
        )
        return (completed.returncode == 0 and is_nonempty_file(summary)
                and valid_report(read_text(summary)) and wrote_vtk(root.resolve(), before))
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        summary.write_bytes(original_report)


def evaluate() -> int:
    root = Path("/home/user/Desktop")
    try:
        ok = check_task(root)
    except Exception:
        ok = False
    return 1 if ok else 0


def main() -> int:
    result = evaluate()
    print("True" if result == 1 else "False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
