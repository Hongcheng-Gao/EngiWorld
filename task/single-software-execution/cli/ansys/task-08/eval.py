import math
from pathlib import Path
import subprocess


DESKTOP = Path(r"C:\Users\user\Desktop")
DB_FILE = DESKTOP / "apdl_thermal_stress.db"
RESULT_FILE = DESKTOP / "apdl_thermal_stress.rst"
REQUIRED_FILES = [DB_FILE, RESULT_FILE]
EXEC_FILE = r"C:\Program Files\ANSYS Inc\v261\ansys\bin\winx64\ANSYS261.exe"
JOBNAME = "eval_apdl_thermal_stress"
MAPDL_PORT = 50108


def is_nonempty_file(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 0


def allsel(mapdl) -> None:
    mapdl.run("ALLSEL,ALL")


def node_at(mapdl, x: float, y: float, z: float, tol: float = 1e-3) -> int:
    allsel(mapdl)
    mapdl.nsel("S", "LOC", "X", x - tol, x + tol)
    mapdl.nsel("R", "LOC", "Y", y - tol, y + tol)
    mapdl.nsel("R", "LOC", "Z", z - tol, z + tol)
    node = int(mapdl.get_value("NODE", 0, "NUM", "MIN"))
    allsel(mapdl)
    if node < 1:
        raise RuntimeError("Node not found.")
    return node


def sort_max(mapdl, item: str, comp: str = "") -> float:
    if comp:
        mapdl.run(f"NSORT,{item},{comp},0,1,ALL")
    else:
        mapdl.run(f"NSORT,{item},,0,1,ALL")
    return float(mapdl.get_value("SORT", 0, "MAX"))


def reaction_fx_on_x(mapdl, x: float, tol: float = 1e-3) -> float:
    allsel(mapdl)
    mapdl.nsel("S", "LOC", "X", x - tol, x + tol)
    if int(mapdl.get_value("NODE", 0, "COUNT")) < 1:
        raise RuntimeError("No support nodes selected.")
    # Sum constrained nodal reactions, including surface loads at the support.
    fx = math.fsum(float(mapdl.get_value("NODE", int(node), "RF", "FX"))
                   for node in mapdl.mesh.nnum)
    allsel(mapdl)
    return fx


def extract_predictions(mapdl) -> dict:
    mapdl.resume(DB_FILE.stem, "db")
    mapdl.post1()
    mapdl.file(RESULT_FILE.stem, RESULT_FILE.suffix.lstrip("."))
    mapdl.set(1, 1)

    mid = node_at(mapdl, x=50.0, y=5.0, z=5.0)
    return {
        "midpoint_uy_mm": float(mapdl.get_value("NODE", mid, "U", "Y")),
        "max_seqv_mpa": sort_max(mapdl, "S", "EQV"),
        "fixed_end_reaction_fx_n": reaction_fx_on_x(mapdl, x=0.0),
    }


def _kill_ansys_related() -> None:
    for target in (
        "ANSYS261.exe",
        "ansys261.exe",
        "ANSYS.exe",
        "ansys.exe",
        "fluent.exe",
        "Fluent.exe",
        "cortex.exe",
        "Cortex.exe",
    ):
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", target],
                capture_output=True,
                creationflags=0x08000000,
            )
        except Exception:
            pass




def _coord_span(arr, axis: int):
    values = [float(v[axis]) for v in arr]
    return min(values), max(values)


def _within(value: float, target: float, tol: float) -> bool:
    return abs(value - target) <= tol


def _check_bounds_from_instruction(mapdl, task_name: str) -> bool:
    nodes = mapdl.mesh.nodes
    if nodes is None or len(nodes) < 2:
        return False

    xmin, xmax = _coord_span(nodes, 0)
    ymin, ymax = _coord_span(nodes, 1)
    zmin, zmax = _coord_span(nodes, 2)

    if task_name == "task-01":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 10.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 10.0, 1e-1) and _within(zmin, 0.0, 1e-2) and _within(zmax, 100.0, 1e-1)
    if task_name == "task-02":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 50.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 1.0, 1e-1)
    if task_name == "task-03":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 100.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 200.0, 1e-1)
    if task_name == "task-04":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 50.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 20.0, 1e-1) and _within(zmin, 0.0, 1e-2) and _within(zmax, 20.0, 1e-1)
    if task_name == "task-05":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 500.0, 5e-1)
    if task_name == "task-06":
        return _within(xmin, 25.0, 1e-1) and _within(xmax, 50.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 10.0, 1e-1)
    if task_name == "task-07":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 100.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 10.0, 1e-1) and _within(zmin, 0.0, 1e-2) and _within(zmax, 10.0, 1e-1)
    if task_name == "task-08":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 100.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 10.0, 1e-1) and _within(zmin, 0.0, 1e-2) and _within(zmax, 10.0, 1e-1)
    if task_name == "task-11":
        return (xmax - xmin) > 10.0 and (ymax - ymin) > 10.0 and (zmax - zmin) > 10.0
    if task_name == "task-12":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 1000.0, 5e-1)
    if task_name == "task-13":
        return _within(ymin, 0.0, 1e-2) and _within(ymax, 50.0, 2e-1)
    if task_name == "task-14":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 500.0, 5e-1)
    if task_name == "task-18":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 100.0, 2e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 100.0, 2e-1)
    if task_name == "task-19":
        return _within(ymin, 0.0, 1e-2) and _within(ymax, 1000.0, 5e-1)
    if task_name == "task-20":
        return _within(xmin, 0.0, 1e-2) and _within(xmax, 100.0, 1e-1) and _within(ymin, 0.0, 1e-2) and _within(ymax, 10.0, 1e-1) and _within(zmin, 0.0, 1e-2) and _within(zmax, 10.0, 1e-1)

    return True


def _material_properties_match(mapdl):
    # Inspect the materials assigned to the modeled body, excluding support,
    # contact and other auxiliary elements with their own material IDs.
    mapdl.allsel()
    mesh = mapdl.mesh
    material_ids = {
        int(material) for kind, material in zip(mesh.etype, mesh.material_type)
        if int(kind) in {185}
    }
    if not material_ids:
        return False
    # Numerical tolerance covers input/storage precision in the stated units.
    requirements = (
        (("EX",), (210000.0,)),
        (("PRXY", "NUXY"), (0.3,)),
        (("ALPX", "CTEX"), (1.5e-05,)),
    )
    for material_id in material_ids:
        for labels, targets in requirements:
            for temperature in (20, 100):
                actual = None
                for label in labels:
                    try:
                        value = float(mapdl.get_value(label, material_id, "TEMP", temperature))
                    except (RuntimeError, ValueError, TypeError):
                        continue
                    if value != 0:
                        actual = value
                        break
                # MAPDL also supports an isotropic elastic table instead of MP data.
                if actual is None and labels[0] in {"EX", "PRXY"}:
                    index = 1 if labels[0] == "EX" else 2
                    try:
                        actual = float(mapdl.get_value(
                            "ELASTIC", material_id, "TEMP", temperature, "CONST", index, "ISOT"
                        ))
                    except (RuntimeError, ValueError, TypeError):
                        return False
                if actual is None or not any(math.isclose(actual, target, rel_tol=1e-4) for target in targets):
                    return False
    return True


def solution_matches_instruction(pred: dict) -> bool:
    if not all(math.isfinite(float(value)) for value in pred.values()):
        return False
    # Restrained axial expansion gives a support reaction of E * A * alpha * delta_T.
    reaction = 210000.0 * 10.0**2 * 1.5e-5 * (100.0 - 20.0)
    return math.isclose(pred["fixed_end_reaction_fx_n"], reaction, rel_tol=0.01)


def passes_process_checks(mapdl, pred: dict, task_name: str) -> bool:
    if not solution_matches_instruction(pred):
        return False
    mapdl.resume(DB_FILE.stem, "db")
    mapdl.finish()
    mapdl.prep7()
    if not _material_properties_match(mapdl):
        return False
    mapdl.finish()
    if not _check_bounds_from_instruction(mapdl, task_name):
        return False

    mapdl.post1()
    mapdl.file(RESULT_FILE.stem, RESULT_FILE.suffix.lstrip("."))
    try:
        mapdl.set("LAST")
    except Exception:
        try:
            mapdl.set(1, 1)
        except Exception:
            return False

    for key, val in pred.items():
        try:
            x = float(val)
        except Exception:
            return False

        lk = key.lower()
        if "temp" in lk and not (-1000.0 <= x <= 5000.0):
            return False
        if "freq" in lk and not (x > 0.0):
            return False
        if "reaction" in lk and abs(x) < 1e-9:
            return False
        if ("uy" in lk or "uz" in lk or "ux" in lk or "rot" in lk) and not (-1e6 <= x <= 1e6):
            return False
        if ("von_mises" in lk or "seqv" in lk or "stress" in lk) and abs(x) < 1e-9:
            return False
        if "final_time" in lk and not (x > 0.0):
            return False

    return True

def result_material_conflicts(path: Path) -> bool:
    """Prove a saved material contradicts the task when scalar MP records suffice.

    A missing reader, a table-based material, or an older record format leaves
    the decision to the original MAPDL model and solution checks.
    """
    try:
        from ansys.mapdl.reader import read_binary

        result = read_binary(str(path))
        values = [row.get("EX") for row in result.materials.values()]
        if not values or any(not isinstance(v, (float, int)) for v in values):
            return False
        targets = (210000.0,)
        # Ignore unused materials: reject here only if no material definition
        # in the result can supply the required scalar property.
        return all(not any(math.isclose(v, target, rel_tol=1e-4) for target in targets)
                   for v in values)
    except Exception:
        return False


def evaluate() -> bool:
    if any(not is_nonempty_file(p) for p in REQUIRED_FILES):
        return False

    if result_material_conflicts(RESULT_FILE):
        return False

    _kill_ansys_related()
    mapdl = None
    ok = False
    try:
        from ansys.mapdl.core import launch_mapdl

        mapdl = launch_mapdl(
            exec_file=EXEC_FILE,
            jobname=JOBNAME,
            run_location=str(DESKTOP),
            nproc=1,
            port=MAPDL_PORT,
            override=True,
        )
        pred = extract_predictions(mapdl)
        ok = passes_process_checks(mapdl, pred, task_name="task-08")
    except Exception:
        ok = False
    finally:
        if mapdl is not None:
            try:
                mapdl.exit()
            except Exception:
                pass
    return ok

def main() -> None:
    print("True" if evaluate() else "False")


if __name__ == "__main__":
    main()
