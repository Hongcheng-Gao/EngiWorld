#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from eval_utils import desktop_root, floats_close, parse_floats, print_result

SPEEDS = (4, 6, 8, 10, 12, 14, 16, 18, 20)
REPORT_SPEEDS = (4, 8, 12, 20)


def reference_curves():
    """Compute both the tabulated and operation-model Ct for the supplied NREL turbine."""
    import floris
    import numpy as np
    import yaml
    from floris import FlorisModel

    config_path = Path(floris.__file__).with_name("default_inputs.yaml")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["farm"].update(layout_x=[0.0], layout_y=[0.0], turbine_type=["nrel_5MW"])
    model = FlorisModel(config)
    model.set(wind_speeds=list(REPORT_SPEEDS), wind_directions=[270.0] * 4,
              turbulence_intensities=[0.06] * 4)
    model.run_no_wake()
    power = model.get_turbine_powers().reshape(-1) / 1000.0
    turbine_table = model.core.farm.turbine_definitions[0]["power_thrust_table"]
    tabulated = np.interp(REPORT_SPEEDS, turbine_table["wind_speed"],
                          turbine_table["thrust_coefficient"])
    modeled = model.get_turbine_thrust_coefficients().reshape(-1)
    return [[float(v) for pair in zip(power, curve) for v in pair] for curve in (tabulated, modeled)]


def record_sweep(script, receipt):
    """Observe successful no-wake runs in the child process for scalar or batched wind speeds."""
    import runpy
    from functools import wraps
    from floris import FlorisModel

    observed = set()
    original = FlorisModel.run_no_wake

    @wraps(original)
    def tracked(model, *args, **kwargs):
        result = original(model, *args, **kwargs)
        farm = model.core.farm
        if len(farm.layout_x) == 1 and farm.turbine_definitions[0]["turbine_type"] == "nrel_5MW":
            observed.update(float(v) for v in model.core.flow_field.wind_speeds)
        return result

    FlorisModel.run_no_wake = tracked
    sys.path.insert(0, str(script.parent))
    sys.argv = [str(script)]
    try:
        runpy.run_path(str(script), run_name="__main__")
    finally:
        receipt.write_text(json.dumps(sorted(observed)), encoding="utf-8")


def check():
    root = desktop_root()
    script = root / "curve.py"
    summary = root / "summary.txt"
    submitted = parse_floats(summary, 8)
    reference = reference_curves()
    if not any(floats_close(submitted, values) for values in reference):
        return False
    original_report = summary.read_bytes()
    summary.unlink()
    try:
        with tempfile.TemporaryDirectory() as temp:
            receipt = Path(temp) / "run.json"
            run = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--observe",
                                  str(script.resolve()), str(receipt)], cwd=root,
                                 capture_output=True, timeout=180, check=False)
            if run.returncode or not receipt.is_file():
                return False
            speeds = json.loads(receipt.read_text(encoding="utf-8"))
            generated = parse_floats(summary, 8)
            return (set(SPEEDS).issubset(speeds) and floats_close(submitted, generated)
                    and any(floats_close(generated, values) for values in reference))
    finally:
        summary.write_bytes(original_report)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--observe":
        record_sweep(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        try:
            ok = check()
        except Exception:
            ok = False
        raise SystemExit(print_result(ok))
