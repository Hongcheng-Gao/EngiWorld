import math
import re
from pathlib import Path
import subprocess


DESKTOP = Path(r"C:\Users\user\Desktop")
EXEC_FILE = r"C:\Program Files\ANSYS Inc\v261\ansys\bin\winx64\ANSYS261.exe"
MAPDL_PORT = 50120
JOBNAME = "eval_wb_conduction"

WBPJ_FILE = DESKTOP / "wb_conduction.wbpj"
DB_FILE = DESKTOP / "wb_conduction.db"
RESULT_FILE = DESKTOP / "wb_conduction.rth"
REQUIRED_FILES = [WBPJ_FILE, DB_FILE, RESULT_FILE]


def is_nonempty_file(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 0



def allsel(mapdl) -> None:
    mapdl.run("ALLSEL,ALL")


def extract_predictions(mapdl) -> dict:
    mapdl.resume(DB_FILE.stem, "db")
    mapdl.post1()
    mapdl.file(RESULT_FILE.stem, RESULT_FILE.suffix.lstrip("."))
    mapdl.set("LAST")

    # A homogeneous steady bar with insulated sides has a linear temperature field.
    # Extract PRNSOL rows so absent/midside temperatures are not treated as zeros.
    allsel(mapdl)
    xyz = dict(zip(map(int, mapdl.mesh.nnum), mapdl.mesh.nodes))
    listing = mapdl.prnsol("TEMP").to_array()
    if not len(listing):
        raise ValueError("Missing nodal temperatures.")
    profile = [(float(xyz[int(row[0])][0]), float(row[1])) for row in listing]
    if not all(math.isfinite(x) and math.isfinite(t) for x, t in profile):
        raise ValueError("Invalid temperature field.")
    xmin, xmax = min(x for x, t in profile), max(x for x, t in profile)
    if not (math.isclose(xmin, min(v[0] for v in xyz.values()), abs_tol=1e-6)
            and math.isclose(xmax, max(v[0] for v in xyz.values()), abs_tol=1e-6)
            and xmax > xmin):
        raise ValueError("The temperature field must cover both ends.")
    # C, K and F are equivalent Workbench output units for the prescribed ends.
    errors = [max(abs(t - (hot + (cold-hot)*(x-xmin)/(xmax-xmin))) * 80.0/(hot-cold)
                  for x, t in profile) for hot, cold in ((100, 20), (373.15, 293.15), (212, 68))]
    return {"max_temperature_profile_error": min(errors)}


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
    body_types = {70, 87, 90, 278, 279, 291}
    # Workbench can choose other formulations in the same physical family.
    if any(int(kind) not in body_types for kind in mesh.etype):
        listing = str(mapdl.etlist()).lower()
        body_types.update(int(n) for n in re.findall(r"\b(?:solid|solsh)(\d+)\b", listing))
    material_ids = {
        int(material) for kind, material in zip(mesh.etype, mesh.material_type)
        if int(kind) in body_types
    }
    if not material_ids:
        return False
    unit_system = int(mapdl.get_value("ACTIVE", 0, "UNITS"))
    # k has dimensions of force / (time * temperature interval).
    # MAPDL's numbered unit systems are SI, CGS, ft-lbf, in-lbf, MKS, MPA and micro-MKS.
    conductivity_units = {1: 1.0, 2: 1e-5, 3: 4.4482216152605 * 1.8,
                          4: 4.4482216152605 * 1.8, 5: 1.0, 6: 1.0, 7: 1e-6}
    temperatures = {1: (293.15, 373.15), 3: (68, 212), 4: (68, 212)}.get(unit_system, (20, 100))
    if unit_system in conductivity_units:
        targets = (50.0 / conductivity_units[unit_system],)
    else:
        # Geometry is verified in mm. Without a declared unit system, support
        # the conventional mm-based W and mW representations: 0.05 W/(mm K)
        # and 50 mW/(mm K). A temperature gradient cannot determine power units.
        targets = tuple(50.0 * watts_to_model_power / 1000.0
                        for watts_to_model_power in (1.0, 1000.0))
    for material_id in material_ids:
        for temperature in temperatures:
            actual = float(mapdl.get_value("KXX", material_id, "TEMP", temperature))
            if not math.isfinite(actual) or actual <= 0:
                return False
            if not any(math.isclose(actual, target, rel_tol=1e-4) for target in targets):
                return False
    return True


def solution_matches_instruction(pred: dict) -> bool:
    if not all(math.isfinite(float(value)) for value in pred.values()):
        return False
    return pred["max_temperature_profile_error"] <= 0.2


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
        # Check W/mm and mW/mm only after establishing the length scale.
        # Models with declared units go through the unit-aware native check below.
        x = result.mesh.nodes[:, 0]
        if (result._resultheader.get("units") != "User Defined"
                or not math.isclose(float(x.max() - x.min()), 100.0, rel_tol=0.002)):
            return False
        values = [row.get("KXX") for row in result.materials.values()]
        if not values or any(not isinstance(v, (float, int)) for v in values):
            return False
        targets = tuple(50.0 * scale / 1000.0 for scale in (1.0, 1000.0))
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
        ok = passes_process_checks(mapdl, pred, task_name="task-20")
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
