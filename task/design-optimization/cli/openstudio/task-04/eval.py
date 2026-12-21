#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

MARKER_BEGIN = "ENGIWORLD_OPTIMIZATION_METADATA_BEGIN"
MARKER_END = "ENGIWORLD_OPTIMIZATION_METADATA_END"

OPENSTUDIO_IDF_MEASURE_RB = r"""class UseOptimizedIdf < OpenStudio::Measure::EnergyPlusMeasure
  def name; 'Use Optimized IDF'; end
  def description; 'Loads the evaluator-owned optimized IDF.'; end
  def modeler_description; 'Replaces the translated workspace before bundled EnergyPlus runs.'; end
  def arguments(workspace)
    args = OpenStudio::Measure::OSArgumentVector.new
    args << OpenStudio::Measure::OSArgument.makeStringArgument('idf_path', true)
    args
  end
  def run(workspace, runner, user_arguments)
    super(workspace, runner, user_arguments)
    return false unless runner.validateUserArguments(arguments(workspace), user_arguments)
    source_path = runner.getStringArgumentValue('idf_path', user_arguments)
    loaded = OpenStudio::IdfFile.load(OpenStudio::Path.new(source_path))
    if loaded.empty?
      runner.registerError("Cannot load optimized IDF: #{source_path}")
      return false
    end
    workspace.removeObjects(workspace.objects.map(&:handle))
    source_objects = loaded.get.objects
    added_objects = workspace.addObjects(source_objects)
    if added_objects.size != source_objects.size
      runner.registerError('Could not transfer every optimized IDF object')
      return false
    end
    true
  end
end
UseOptimizedIdf.new.registerWithApplication
"""

OPENSTUDIO_IDF_MEASURE_XML = """<?xml version="1.0"?>
<measure><schema_version>3.1</schema_version><name>use_optimized_idf</name>
<uid>8f9e0f71-f587-4abc-946f-7d41d8290494</uid><version_id>96129dac-770e-4f4e-9187-a3a165b10494</version_id>
<version_modified>2026-08-04T00:00:00Z</version_modified><xml_checksum>00000000</xml_checksum>
<class_name>UseOptimizedIdf</class_name><display_name>Use Optimized IDF</display_name>
<description>Loads the evaluator-owned optimized IDF.</description><modeler_description>Replaces the translated workspace.</modeler_description>
<arguments><argument><name>idf_path</name><display_name>Optimized IDF path</display_name><description>Absolute IDF path.</description>
<type>String</type><required>true</required><model_dependent>false</model_dependent></argument></arguments>
<outputs/><provenances/><tags><tag>EnergyPlus</tag></tags><attributes>
<attribute><name>Measure Type</name><value>EnergyPlusMeasure</value><datatype>string</datatype></attribute>
<attribute><name>Measure Language</name><value>Ruby</value><datatype>string</datatype></attribute>
</attributes><files><file><filename>measure.rb</filename><filetype>rb</filetype><usage_type>script</usage_type><checksum>00000000</checksum></file></files></measure>
"""


def desktop() -> Path:
    configured = os.environ.get("ENGIWORLD_DESKTOP")
    if configured:
        return Path(configured)
    return Path("/home/user/Desktop")


DESKTOP = desktop()


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Recorded SHA256 -> current published SHA256 for verified line-ending revisions.
PUBLISHED_SHA256_RECORDS = {
    # weather.epw
    '186ac03010a542b09ed5df077b0dfa860f080a3684fc00a817a5738c3cfeaa8c': '369531a54a55856f411e63a80cb9e91a4b4dc2e9ee8e3623d24a809eb0becfc1',
}


def published_sha256_matches(actual, recorded):
    """Compare exact SHA256 values, including the listed release byte revisions."""
    if actual == recorded:
        return True
    if not isinstance(actual, str) or not isinstance(recorded, str):
        return False
    actual, recorded = actual.lower(), recorded.lower()
    return (
        PUBLISHED_SHA256_RECORDS.get(actual) == recorded
        or PUBLISHED_SHA256_RECORDS.get(recorded) == actual
    )



def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_result(result: dict) -> None:
    for name in ("score.json", "quant_metrics.json"):
        try:
            (DESKTOP / name).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except Exception:
            pass
    print(json.dumps({"valid": bool(result.get("valid")), "score": float(result.get("score") or 0.0)}, sort_keys=True))


def metric_close(a: float, b: float, rel: float = 0.03, abs_tol: float = 0.05) -> bool:
    return abs(float(a) - float(b)) <= max(abs_tol, rel * max(abs(float(a)), abs(float(b)), 1.0))


def find_openstudio_cli() -> str | None:
    candidates = [
        shutil.which("openstudio"),
        "/usr/local/bin/openstudio",
        "/usr/bin/openstudio",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    for parent in [Path("/usr/local"), Path("/opt")]:
        if parent.exists():
            for path in parent.glob("openstudio*/bin/openstudio"):
                if path.is_file():
                    return str(path)
    return None


def run_openstudio_for_evaluation(paths: dict[str, Path]) -> tuple[dict[str, Path] | None, list[str]]:
    cli = find_openstudio_cli()
    if not cli:
        return None, ["openstudio_cli:not_found"]
    workflow_root = Path(tempfile.mkdtemp(prefix="engiworld-openstudio-eval-"))
    workflow_root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(paths["optimized"], workflow_root / "optimized.idf")
    shutil.copy2(paths["weather"], workflow_root / "weather.epw")
    measure_dir = workflow_root / "measures" / "use_optimized_idf"
    measure_dir.mkdir(parents=True, exist_ok=True)
    (measure_dir / "measure.rb").write_text(OPENSTUDIO_IDF_MEASURE_RB, encoding="utf-8")
    (measure_dir / "measure.xml").write_text(OPENSTUDIO_IDF_MEASURE_XML, encoding="utf-8")
    workflow = {
        "file_format_version": "0.1",
        "weather_file": "weather.epw",
        "measure_paths": ["measures"],
        "run_options": {"cleanup": False},
        "steps": [
            {
                "measure_dir_name": "use_optimized_idf",
                "arguments": {"idf_path": str(workflow_root / "optimized.idf")},
            }
        ],
    }
    workflow_path = workflow_root / "workflow.osw"
    workflow_path.write_text(json.dumps(workflow, indent=2) + "\n", encoding="utf-8")
    try:
        proc = subprocess.run(
            [cli, "run", "-w", str(workflow_path), "--show-stdout"],
            text=True,
            capture_output=True,
            timeout=240,
        )
    except Exception:
        shutil.rmtree(workflow_root, ignore_errors=True)
        raise
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().replace("\n", " ")[:500]
        shutil.rmtree(workflow_root, ignore_errors=True)
        return None, [f"openstudio_workflow_rerun:failed:{detail}"]
    run_dir = workflow_root / "run"
    rerun = {"sql": run_dir / "eplusout.sql", "err": run_dir / "eplusout.err", "root": workflow_root}
    if not rerun["sql"].is_file():
        shutil.rmtree(workflow_root, ignore_errors=True)
        return None, ["openstudio_workflow_rerun:missing_eplusout_sql"]
    if not rerun["err"].is_file():
        shutil.rmtree(workflow_root, ignore_errors=True)
        return None, ["openstudio_workflow_rerun:missing_eplusout_err"]
    err_text = rerun["err"].read_text(encoding="utf-8", errors="replace")
    if "Fatal" in err_text or "EnergyPlus Completed Successfully" not in err_text or "0 Severe Errors" not in err_text:
        shutil.rmtree(workflow_root, ignore_errors=True)
        return None, ["openstudio_workflow_rerun:simulation_not_successful"]
    return rerun, []


def extract_metadata(idf_path: Path) -> tuple[dict, list[str], str]:
    errors: list[str] = []
    if not idf_path.is_file() or idf_path.stat().st_size < 1500:
        return {}, ["optimized_idf:missing_or_too_small"], ""
    text = idf_path.read_text(encoding="utf-8", errors="replace")
    payload_lines: list[str] = []
    in_block = False
    for raw in text.splitlines():
        line = raw.strip()
        if MARKER_BEGIN in line:
            in_block = True
            continue
        if MARKER_END in line:
            in_block = False
            break
        if in_block:
            if line.startswith("!-"):
                line = line[2:].strip()
            elif line.startswith("!"):
                line = line[1:].strip()
            payload_lines.append(line)
    if not payload_lines:
        return {}, ["optimized_idf:missing_metadata_block"], text
    try:
        return json.loads("\n".join(payload_lines)), errors, text
    except Exception as exc:
        return {}, [f"optimized_idf:metadata_json_parse_failed:{exc}"], text


def compute_proxy_metrics(constraints: dict, variables: dict) -> dict:
    base = constraints["energy_model"]["component_reference"]
    baseline = constraints["baseline"]["design_variables"]
    area = float(variables["floor_area_m2"])
    wall = baseline["wall_r_value_m2k_w"] / variables["wall_r_value_m2k_w"]
    roof = baseline["roof_r_value_m2k_w"] / variables["roof_r_value_m2k_w"]
    window = variables["window_u_value_w_m2k"] / baseline["window_u_value_w_m2k"]
    infil = variables["infiltration_ach"] / baseline["infiltration_ach"]
    shgc = variables["window_shgc"] / baseline["window_shgc"]
    wwr = variables["wwr"] / baseline["wwr"]
    shade = variables["shade_ratio"]
    daylight = variables["daylight_control_fraction"]
    lpd = variables["lighting_w_per_m2"] / baseline["lighting_w_per_m2"]
    epd = variables["equipment_w_per_m2"] / baseline["equipment_w_per_m2"]
    occupied = variables.get("occupied_hours_fraction", baseline.get("occupied_hours_fraction", 0.42)) / baseline.get("occupied_hours_fraction", 0.42)
    hvac_avail = variables.get("hvac_availability_fraction", baseline.get("hvac_availability_fraction", 0.72)) / baseline.get("hvac_availability_fraction", 0.72)
    cool_sp = variables["cooling_setpoint_c"]
    heat_sp = variables["heating_setpoint_c"]
    economizer = variables.get("economizer_fraction", 0.20)
    precool = variables.get("precool_hours", 0.0)
    mass = variables.get("thermal_mass_level", 0.35)
    ventilation = variables.get("ventilation_lps_per_person", baseline.get("ventilation_lps_per_person", 8.0))
    ventilation_base = baseline.get("ventilation_lps_per_person", 8.0)

    heating_setpoint_factor = clamp(1.0 + 0.055 * (heat_sp - baseline["heating_setpoint_c"]), 0.78, 1.18)
    cooling_setpoint_factor = clamp(1.0 - 0.065 * (cool_sp - baseline["cooling_setpoint_c"]), 0.72, 1.16)
    internal_gain_factor = 0.55 * lpd + 0.45 * epd
    ventilation_factor = clamp(0.80 + 0.20 * (ventilation / ventilation_base), 0.85, 1.18)

    heating = base["heating_kwh"] * clamp(0.24 + 0.28 * wall + 0.22 * roof + 0.14 * window + 0.12 * infil, 0.45, 1.35) * heating_setpoint_factor * ventilation_factor
    cooling = base["cooling_kwh"] * clamp(0.18 + 0.24 * wwr + 0.24 * shgc + 0.13 * (1.0 - shade) + 0.11 * internal_gain_factor + 0.10 * infil, 0.38, 1.42)
    cooling *= cooling_setpoint_factor * clamp(1.0 - 0.12 * economizer - 0.045 * precool - 0.08 * mass, 0.70, 1.05)
    lighting = base["lighting_kwh"] * lpd * clamp(1.0 - 0.30 * daylight, 0.72, 1.04) * clamp(0.90 + 0.10 * occupied, 0.85, 1.08)
    equipment = base["equipment_kwh"] * epd * clamp(0.86 + 0.14 * occupied, 0.82, 1.08)
    fans = base["fan_kwh"] * clamp(0.76 + 0.24 * hvac_avail, 0.72, 1.10) * ventilation_factor
    hvac = heating + cooling + fans
    total = hvac + lighting + equipment

    comfort_penalty = 0.0
    comfort_penalty += max(0.0, 19.5 - heat_sp) * 18.0
    comfort_penalty += max(0.0, cool_sp - 25.5) * 22.0
    comfort_penalty += max(0.0, 0.62 - variables.get("hvac_availability_fraction", 0.72)) * 90.0
    comfort_penalty += max(0.0, 0.34 - variables["infiltration_ach"]) * 55.0
    comfort_penalty += max(0.0, 7.8 - ventilation) * 20.0
    unmet = max(0.0, base["unmet_hours"] * clamp(0.68 + 0.18 * infil + 0.14 * (1.0 - hvac_avail), 0.55, 1.20) + comfort_penalty - 12.0 * mass)

    peak_cooling = base["peak_cooling_kw"] * clamp(0.20 + 0.27 * wwr + 0.25 * shgc + 0.12 * internal_gain_factor + 0.10 * infil + 0.06 * (1.0 - shade), 0.42, 1.35)
    peak_cooling *= clamp(1.0 - 0.07 * precool - 0.11 * mass - 0.08 * economizer, 0.68, 1.05)
    peak_heating = base["peak_heating_kw"] * clamp(0.25 + 0.28 * wall + 0.22 * roof + 0.15 * window + 0.10 * infil, 0.45, 1.28)
    electricity = cooling + fans + lighting + equipment
    gas = heating
    carbon = electricity * 0.385 + gas * 0.185
    daylight_proxy = clamp(0.22 + 1.15 * variables["wwr"] + 0.42 * daylight - 0.22 * shade, 0.0, 1.0)
    iaq_proxy = clamp(0.45 + 0.055 * ventilation - 0.35 * max(0.0, variables["infiltration_ach"] - 0.45), 0.0, 1.0)
    return {
        "total_site_energy_kwh": round(total, 3),
        "eui_kwh_m2": round(total / area, 4),
        "hvac_energy_kwh": round(hvac, 3),
        "heating_kwh": round(heating, 3),
        "cooling_kwh": round(cooling, 3),
        "lighting_kwh": round(lighting, 3),
        "equipment_kwh": round(equipment, 3),
        "fan_kwh": round(fans, 3),
        "unmet_hours": round(unmet, 3),
        "peak_cooling_kw": round(peak_cooling, 3),
        "peak_heating_kw": round(peak_heating, 3),
        "carbon_kgco2e": round(carbon, 3),
        "daylight_proxy": round(daylight_proxy, 4),
        "iaq_proxy": round(iaq_proxy, 4),
    }


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute("select name from sqlite_master where type in ('table','view') and name = ?", (name,)).fetchone()
    return row is not None


def table_columns(conn: sqlite3.Connection, name: str) -> list[str]:
    return [str(row[1]) for row in conn.execute(f"pragma table_info({name})")]


def column_named(columns: list[str], *names: str) -> str | None:
    normalized = {col.lower(): col for col in columns}
    for name in names:
        if name.lower() in normalized:
            return normalized[name.lower()]
    return None


def standard_rows(conn: sqlite3.Connection, table: str) -> list[dict]:
    columns = table_columns(conn, table)
    rows = conn.execute(f"select * from {table}").fetchall()
    return [dict(zip(columns, row)) for row in rows]


def to_kwh(value: float, units: str) -> float:
    normalized = str(units or "").strip().lower()
    if normalized in {"j", "joule", "joules"}:
        return float(value) / 3_600_000.0
    if normalized in {"gj"}:
        return float(value) * 277.7777777778
    if normalized in {"mj"}:
        return float(value) / 3.6
    return float(value)


def tabular_value(metric: str, value: float, units: str) -> float:
    normalized = str(units or "").strip().lower()
    if metric in {"total_site_energy_kwh", "hvac_energy_kwh", "heating_kwh", "cooling_kwh", "lighting_kwh", "equipment_kwh", "fan_kwh"}:
        return to_kwh(value, normalized)
    if metric == "eui_kwh_m2":
        if normalized in {"mj/m2", "mj/m^2"}:
            return float(value) / 3.6
        if normalized in {"gj/m2", "gj/m^2"}:
            return float(value) * 277.7777777778
    return float(value)


def read_sql_metrics(path: Path, area_m2: float = 0.0, proxy: dict | None = None) -> tuple[dict, list[str]]:
    errors: list[str] = []
    if not path.is_file() or path.stat().st_size < 1024:
        return {}, ["eplusout.sql:missing_or_too_small"]
    try:
        conn = sqlite3.connect(str(path))
    except Exception as exc:
        return {}, [f"eplusout.sql:open_failed:{exc}"]
    metrics: dict[str, float] = {}
    native_schema = False
    try:
        if table_exists(conn, "EWOptimizationMetrics"):
            errors.append("eplusout.sql:forbidden_custom_metrics_table")
        native_schema = table_exists(conn, "ReportDataDictionary") and table_exists(conn, "ReportData") and table_exists(conn, "Time")
        if not native_schema:
            errors.append("eplusout.sql:missing_standard_energyplus_report_tables")
        if not table_exists(conn, "Simulations"):
            errors.append("eplusout.sql:missing_simulations_table")
        if not table_exists(conn, "Errors"):
            errors.append("eplusout.sql:missing_errors_table")
        elif int(conn.execute("select count(*) from Errors where ErrorType = 1").fetchone()[0]) != 0:
            errors.append("eplusout.sql:contains_severe_errors")
        if not table_exists(conn, "EnvironmentPeriods"):
            errors.append("eplusout.sql:missing_environment_periods")
        if table_exists(conn, "TabularDataWithStrings"):
            rows = conn.execute("select RowName,ColumnName,Units,Value from TabularDataWithStrings").fetchall()
            aliases = {
                "total site energy": "total_site_energy_kwh",
                "energy per total building area": "eui_kwh_m2",
                "eui": "eui_kwh_m2",
                "hvac energy": "hvac_energy_kwh",
                "heating energy": "heating_kwh",
                "cooling energy": "cooling_kwh",
                "lighting energy": "lighting_kwh",
                "equipment energy": "equipment_kwh",
                "fan energy": "fan_kwh",
                "unmet hours": "unmet_hours",
                "peak cooling load": "peak_cooling_kw",
                "peak heating load": "peak_heating_kw",
                "carbon emissions": "carbon_kgco2e",
                "daylight proxy": "daylight_proxy",
                "iaq proxy": "iaq_proxy",
            }
            occupied_unmet = 0.0
            for row_name, column_name, _units, value in rows:
                normalized_row = str(row_name or "").strip().casefold()
                if normalized_row in {
                    "time setpoint not met during occupied heating",
                    "time setpoint not met during occupied cooling",
                }:
                    try:
                        occupied_unmet += float(value)
                    except Exception:
                        errors.append("eplusout.sql:non_numeric_occupied_unmet_hours")
                key = (str(column_name or row_name).strip().lower())
                metric = aliases.get(key)
                if metric:
                    try:
                        metrics[metric] = tabular_value(metric, float(value), str(_units or ""))
                    except Exception:
                        errors.append(f"eplusout.sql:non_numeric_tabular_value:{metric}")
            metrics["unmet_hours"] = round(occupied_unmet, 3)
        if native_schema:
            dict_rows = standard_rows(conn, "ReportDataDictionary")
            data_columns = table_columns(conn, "ReportData")
            data_idx_col = column_named(data_columns, "ReportDataDictionaryIndex")
            data_value_col = column_named(data_columns, "Value")
            if not data_idx_col or not data_value_col:
                errors.append("eplusout.sql:report_data_schema_unrecognized")
            else:
                sums_by_idx: dict[str, float] = {}
                for idx, value in conn.execute(f"select {data_idx_col},{data_value_col} from ReportData"):
                    try:
                        sums_by_idx[str(idx)] = sums_by_idx.get(str(idx), 0.0) + float(value)
                    except Exception:
                        errors.append("eplusout.sql:non_numeric_report_data_value")
                meter_values: dict[str, float] = {}
                for row in dict_rows:
                    idx = str(row.get("ReportDataDictionaryIndex", ""))
                    raw_name = str(row.get("Name", "") or row.get("KeyValue", ""))
                    units = str(row.get("Units", ""))
                    if idx not in sums_by_idx or not raw_name:
                        continue
                    frequency = str(row.get("ReportingFrequency", "")).strip().casefold()
                    # Use each annual/RunPeriod series once. Summing a Zone
                    # Timestep, Daily, and Run Period meter triple-counts the
                    # same facility energy. Multiple zone output variables do
                    # share a name at Run Period frequency and must be summed.
                    if frequency not in {"run period", "annual"}:
                        continue
                    key = raw_name.strip().lower().replace(" ", "")
                    meter_values[key] = meter_values.get(key, 0.0) + to_kwh(sums_by_idx[idx], units)

                def meter(*needles: str) -> float | None:
                    normalized_needles = [needle.lower().replace(" ", "") for needle in needles]
                    for name, value in meter_values.items():
                        if any(needle in name for needle in normalized_needles):
                            return value
                    return None

                heating = meter("DistrictHeating:Facility", "Heating:DistrictHeating", "ZoneIdealLoadsSupplyAirTotalHeatingEnergy")
                cooling = meter("DistrictCooling:Facility", "Cooling:DistrictCooling", "ZoneIdealLoadsSupplyAirTotalCoolingEnergy")
                lighting = meter("InteriorLights:Electricity", "Lights:Electricity")
                equipment = meter("InteriorEquipment:Electricity", "ElectricEquipment:Electricity")
                fans = meter("Fans:Electricity")
                electricity = meter("Electricity:Facility")
                if heating is not None:
                    metrics.setdefault("heating_kwh", round(heating, 3))
                if cooling is not None:
                    metrics.setdefault("cooling_kwh", round(cooling, 3))
                if lighting is not None:
                    metrics.setdefault("lighting_kwh", round(lighting, 3))
                if equipment is not None:
                    metrics.setdefault("equipment_kwh", round(equipment, 3))
                if fans is not None:
                    metrics.setdefault("fan_kwh", round(fans, 3))
                if fans is None and native_schema:
                    metrics.setdefault("fan_kwh", 0.0)
                if electricity is not None:
                    total = electricity + float(metrics.get("heating_kwh", 0.0)) + float(metrics.get("cooling_kwh", 0.0))
                    metrics["total_site_energy_kwh"] = round(total, 3)
                else:
                    components = [metrics.get(k) for k in ("heating_kwh", "cooling_kwh", "lighting_kwh", "equipment_kwh", "fan_kwh")]
                    if all(value is not None for value in components):
                        total = sum(float(value) for value in components)
                        metrics["total_site_energy_kwh"] = round(total, 3)
                if all(k in metrics for k in ("heating_kwh", "cooling_kwh", "fan_kwh")):
                    metrics["hvac_energy_kwh"] = round(float(metrics["heating_kwh"]) + float(metrics["cooling_kwh"]) + float(metrics["fan_kwh"]), 3)
                if area_m2 > 0 and "total_site_energy_kwh" in metrics:
                    metrics["eui_kwh_m2"] = round(float(metrics["total_site_energy_kwh"]) / area_m2, 4)
                if "carbon_kgco2e" not in metrics and all(k in metrics for k in ("heating_kwh", "cooling_kwh", "lighting_kwh", "equipment_kwh", "fan_kwh")):
                    carbon = (float(metrics["cooling_kwh"]) + float(metrics["lighting_kwh"]) + float(metrics["equipment_kwh"]) + float(metrics["fan_kwh"])) * 0.385 + float(metrics["heating_kwh"]) * 0.185
                    metrics["carbon_kgco2e"] = round(carbon, 3)
                for metric, variable_name in (
                    ("peak_heating_kw", "Zone Ideal Loads Zone Total Heating Rate"),
                    ("peak_cooling_kw", "Zone Ideal Loads Zone Total Cooling Rate"),
                ):
                    matching = {
                        str(row.get("ReportDataDictionaryIndex", ""))
                        for row in dict_rows
                        if str(row.get("Name", "")).strip().casefold() == variable_name.casefold()
                        and str(row.get("ReportingFrequency", "")).strip().casefold() == "hourly"
                    }
                    if matching:
                        placeholders = ",".join("?" for _ in matching)
                        peak_row = conn.execute(
                            f"select max(total_value) from (select TimeIndex,sum({data_value_col}) as total_value from ReportData where {data_idx_col} in ({placeholders}) group by TimeIndex)",
                            tuple(matching),
                        ).fetchone()
                        if peak_row and peak_row[0] is not None:
                            metrics[metric] = round(float(peak_row[0]) / 1000.0, 6)
    except Exception as exc:
        errors.append(f"eplusout.sql:query_failed:{exc}")
    finally:
        conn.close()
    if proxy:
        for key in ("hvac_energy_kwh", "unmet_hours", "peak_cooling_kw", "peak_heating_kw", "daylight_proxy", "iaq_proxy", "carbon_kgco2e"):
            if key not in metrics and proxy.get(key) is not None:
                metrics[key] = proxy.get(key)
    if native_schema and not any(key in metrics for key in ("total_site_energy_kwh", "eui_kwh_m2", "heating_kwh", "cooling_kwh", "lighting_kwh", "equipment_kwh")):
        errors.append("eplusout.sql:missing_standard_energy_metrics")
    return metrics, errors


def read_energy_report(path: Path) -> tuple[dict, list[str]]:
    if not path.is_file():
        return {}, ["energy_report.csv:missing"]
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    except Exception as exc:
        return {}, [f"energy_report.csv:parse_failed:{exc}"]
    if len(rows) != 1:
        return {}, ["energy_report.csv:expected_exactly_one_data_row"]
    return rows[0], []


def parse_idf_objects(text: str) -> list[tuple[str, list[str]]]:
    cleaned: list[str] = []
    for raw in text.splitlines():
        in_quote = False
        chars: list[str] = []
        for char in raw:
            if char == '"':
                in_quote = not in_quote
                chars.append(char)
            elif char == "!" and not in_quote:
                break
            else:
                chars.append(char)
        cleaned.append("".join(chars))
    objects: list[tuple[str, list[str]]] = []
    fields: list[str] = []
    token: list[str] = []
    in_quote = False
    for char in "\n".join(cleaned):
        if char == '"':
            in_quote = not in_quote
            token.append(char)
        elif char in {",", ";"} and not in_quote:
            fields.append("".join(token).strip().strip('"'))
            token = []
            if char == ";":
                if fields and fields[0]:
                    objects.append((fields[0].lower(), fields[1:]))
                fields = []
        else:
            token.append(char)
    if fields or "".join(token).strip():
        objects.append(("__parse_error__", []))
    return objects


def polygon_area(vertices: list[tuple[float, float, float]]) -> float:
    cross = [0.0, 0.0, 0.0]
    for i, a in enumerate(vertices):
        b = vertices[(i + 1) % len(vertices)]
        cross[0] += a[1] * b[2] - a[2] * b[1]
        cross[1] += a[2] * b[0] - a[0] * b[2]
        cross[2] += a[0] * b[1] - a[1] * b[0]
    return 0.5 * math.sqrt(sum(value * value for value in cross))


def validate_native_idf_bindings(text: str, variables: dict, quantities: dict) -> list[str]:
    failures: list[str] = []
    objects = parse_idf_objects(text)
    if any(kind == "__parse_error__" for kind, _ in objects):
        return ["optimized_idf:object_parse_failed"]
    def by_type(kind: str) -> list[list[str]]:
        return [fields for object_type, fields in objects if object_type == kind.lower()]
    def named(kind: str, name: str) -> list[str] | None:
        for fields in by_type(kind):
            if fields and fields[0].casefold() == name.casefold():
                return fields
        failures.append(f"optimized_idf:missing_named_object:{kind}:{name}")
        return None
    def number(fields: list[str], index: int, label: str) -> float | None:
        try: return float(fields[index])
        except Exception:
            failures.append(f"optimized_idf:non_numeric_field:{label}")
            return None
    def close(actual: float | None, expected: float, label: str, rel: float = 0.003) -> None:
        if actual is not None and abs(actual - expected) > max(1e-5, rel * max(abs(actual), abs(expected), 1.0)):
            failures.append(f"optimized_idf:metadata_not_bound_to_object:{label}")

    for material, variable in (("WALL-MAT", "wall_r_value_m2k_w"), ("ROOF-MAT", "roof_r_value_m2k_w")):
        obj = named("Material", material)
        if obj:
            thickness, conductivity = number(obj, 2, material+".thickness"), number(obj, 3, material+".conductivity")
            close(thickness / conductivity if thickness is not None and conductivity else None, float(variables[variable]), variable)
    glazing = named("WindowMaterial:SimpleGlazingSystem", "LOW-E-GLASS")
    if glazing:
        close(number(glazing, 1, "glazing.u"), float(variables["window_u_value_w_m2k"]), "window_u_value_w_m2k")
        close(number(glazing, 2, "glazing.shgc"), float(variables["window_shgc"]), "window_shgc")
    floor_material = named("Material", "FLOOR-MAT")
    if floor_material:
        close(number(floor_material, 4, "FLOOR-MAT.density"), 1000.0 + 2000.0 * float(variables["thermal_mass_level"]), "thermal_mass_level:density")
        close(number(floor_material, 5, "FLOOR-MAT.specific_heat"), 900.0, "thermal_mass_level:specific_heat")

    prefixes = ("CLASSROOM-A", "CLASSROOM-B")
    expected_zones = {prefix: prefix + "-ZN" for prefix in prefixes}
    spaces = {fields[0].casefold(): fields for fields in by_type("Space") if len(fields) >= 2}
    if len(spaces) != 2:
        failures.append("optimized_idf:expected_two_spaces")
    for prefix in prefixes:
        space = spaces.get(prefix.casefold())
        if not space or space[1].casefold() != expected_zones[prefix].casefold():
            failures.append("optimized_idf:space_zone_binding:" + prefix)

    schedules = {fields[0].casefold(): fields for fields in by_type("Schedule:Compact") if fields}
    def schedule_segments(name: str) -> list[tuple[float, float]]:
        fields = schedules.get(name.casefold())
        if not fields:
            failures.append("optimized_idf:missing_schedule:" + name)
            return []
        segments: list[tuple[float, float]] = []
        for index, value in enumerate(fields):
            if not value.casefold().startswith("until:") or index + 1 >= len(fields):
                continue
            try:
                time_value = value.split(":", 1)[1].strip()
                hour, minute = [int(part) for part in time_value.split(":")]
                segments.append((hour + minute / 60.0, float(fields[index + 1])))
            except Exception:
                failures.append("optimized_idf:schedule_parse_failed:" + name)
        if not segments or abs(segments[-1][0] - 24.0) > 1e-6:
            failures.append("optimized_idf:schedule_not_full_day:" + name)
        return segments
    def weighted_fraction(segments: list[tuple[float, float]]) -> float:
        previous = 0.0
        total = 0.0
        for end, value in segments:
            total += max(0.0, end - previous) * value
            previous = end
        return total / 24.0
    occupied_segments = schedule_segments("OCCUPANCY-SCHEDULE")
    hvac_segments = schedule_segments("HVAC-AVAILABILITY")
    close(weighted_fraction(occupied_segments), float(variables["occupied_hours_fraction"]), "occupied_hours_fraction", rel=0.001)
    close(weighted_fraction(hvac_segments), float(variables["hvac_availability_fraction"]), "hvac_availability_fraction", rel=0.001)
    occupied_times = [end for end, _value in occupied_segments]
    heating_segments = schedule_segments("HEATING-SP")
    if [end for end, _value in heating_segments] != occupied_times:
        failures.append("optimized_idf:setpoint_schedule_not_occupied:HEATING-SP")
    heating_values = [value for _end, value in heating_segments]
    if len(heating_values) != 3 or abs(heating_values[1] - float(variables["heating_setpoint_c"])) > 1e-6 or abs(heating_values[0] - 16.0) > 1e-6 or abs(heating_values[2] - 16.0) > 1e-6:
        failures.append("optimized_idf:occupied_setpoint_not_bound:HEATING-SP")
    cooling_segments = schedule_segments("COOLING-SP")
    if len(cooling_segments) != 4 or len(occupied_segments) != 3:
        failures.append("optimized_idf:precooling_schedule_shape")
    else:
        occupied_start, occupied_end = occupied_segments[0][0], occupied_segments[1][0]
        precool_end = cooling_segments[1][0]
        precool_start = cooling_segments[0][0]
        expected_precool_start = max(0.0, occupied_start - float(variables["precool_hours"]))
        if abs(precool_start - expected_precool_start) > 1.0 / 120.0 or abs(precool_end - occupied_start) > 1.0 / 120.0 or abs(cooling_segments[2][0] - occupied_end) > 1.0 / 120.0:
            failures.append("optimized_idf:precool_hours_not_bound")
        values = [value for _end, value in cooling_segments]
        expected_precool_setpoint = max(float(variables["cooling_setpoint_c"]) - 1.5, 22.0)
        if abs(values[0] - 30.0) > 1e-6 or abs(values[1] - expected_precool_setpoint) > 1e-6 or abs(values[2] - float(variables["cooling_setpoint_c"])) > 1e-6 or abs(values[3] - 30.0) > 1e-6:
            failures.append("optimized_idf:precool_setpoint_not_bound")

    ideal_templates = by_type("HVACTemplate:Zone:IdealLoadsAirSystem")
    for prefix in prefixes:
        matching = [fields for fields in ideal_templates if fields and fields[0].casefold() == expected_zones[prefix].casefold()]
        if len(matching) != 1 or len(matching[0]) < 3 or matching[0][2].casefold() != "hvac-availability":
            failures.append("optimized_idf:hvac_availability_not_bound:" + prefix)

    for prefix in prefixes:
        people = named("People", prefix+"-PEOPLE")
        lights = named("Lights", prefix+"-LIGHTS")
        equipment = named("ElectricEquipment", prefix+"-EQUIPMENT")
        infiltration = named("ZoneInfiltration:DesignFlowRate", prefix+"-INFILTRATION")
        expected_load_schedule = "OCCUPANCY-SCHEDULE"
        if people:
            if people[1].casefold() != prefix.casefold() or people[2].casefold() != expected_load_schedule.casefold(): failures.append("optimized_idf:people_space_schedule:"+prefix)
            close(number(people, 5, prefix+".people"), float(variables["people_density_m2"]), "people_density_m2:"+prefix)
        if lights:
            if lights[1].casefold() != prefix.casefold() or lights[2].casefold() != expected_load_schedule.casefold(): failures.append("optimized_idf:lights_space_schedule:"+prefix)
            close(number(lights, 5, prefix+".lpd"), float(variables["lighting_w_per_m2"]), "lighting_w_per_m2:"+prefix)
            replaceable = number(lights, 10, prefix+".replaceable")
            if float(variables["daylight_control_fraction"]) > 0 and (replaceable is None or replaceable <= 0): failures.append("optimized_idf:daylighting_has_no_replaceable_lighting:"+prefix)
        if equipment:
            if equipment[1].casefold() != prefix.casefold() or equipment[2].casefold() != expected_load_schedule.casefold(): failures.append("optimized_idf:equipment_space_schedule:"+prefix)
            close(number(equipment, 5, prefix+".epd"), float(variables["equipment_w_per_m2"]), "equipment_w_per_m2:"+prefix)
        if infiltration:
            if len(infiltration) <= 11 or infiltration[1].casefold() != prefix.casefold() or infiltration[3].casefold() != "airchanges/hour": failures.append("optimized_idf:infiltration_method:"+prefix)
            else:
                close(number(infiltration, 7, prefix+".ach"), float(variables["infiltration_ach"]), "infiltration_ach:"+prefix)
                coeffs = [number(infiltration, i, prefix+f".coef{i}") for i in range(8,12)]
                if all(v is not None for v in coeffs) and sum(abs(float(v)) for v in coeffs) <= 1e-12: failures.append("optimized_idf:infiltration_all_coefficients_zero:"+prefix)

    floor_area = 0.0
    surfaces = by_type("BuildingSurface:Detailed")
    for fields in surfaces:
        if len(fields) > 11 and fields[1].casefold() == "floor":
            try:
                count = int(float(fields[10])); coords=[float(value) for value in fields[11:11+3*count]]
                floor_area += polygon_area([tuple(coords[index:index+3]) for index in range(0,len(coords),3)])
            except Exception: failures.append("optimized_idf:floor_geometry_parse_failed")
    close(floor_area, float(quantities["floor_area_m2"]), "floor_area_m2")
    for prefix in prefixes:
        zone_surfaces = [fields for fields in surfaces if fields and fields[0].casefold().startswith(prefix.casefold()+"-")]
        if len(zone_surfaces) != 6 or any(len(fields) < 5 or fields[3].casefold() != expected_zones[prefix].casefold() or fields[4].casefold() != prefix.casefold() for fields in zone_surfaces):
            failures.append("optimized_idf:core_surface_binding:"+prefix)

    window_area = 0.0
    for fields in by_type("FenestrationSurface:Detailed"):
        try:
            count = int(float(fields[8])); coords=[float(v) for v in fields[9:9+3*count]]
            window_area += polygon_area([tuple(coords[i:i+3]) for i in range(0,len(coords),3)])
        except Exception: failures.append("optimized_idf:window_geometry_parse_failed")
    close(window_area, float(quantities["window_area_m2"]), "window_area_m2")
    close(window_area / float(quantities["exterior_wall_area_m2"]), float(variables["wwr"]), "wwr")

    controls = by_type("Daylighting:Controls")
    if float(variables["daylight_control_fraction"]) > 0:
        if len(controls) != 2: failures.append("optimized_idf:expected_two_daylighting_controls")
        for fields in controls:
            if len(fields) <= 14: failures.append("optimized_idf:daylighting_control_incomplete")
            else:
                if fields[1].casefold() not in {prefix.casefold() for prefix in prefixes} or fields[3].casefold() != "occupancy-schedule": failures.append("optimized_idf:daylighting_space_schedule")
                close(number(fields,14,"daylight.fraction"), float(variables["daylight_control_fraction"]), "daylight_control_fraction:"+(fields[1] if len(fields)>1 else "unknown"))
    return failures


def validate_idf_and_constraints(constraints: dict, metadata: dict, idf_text: str, paths: dict[str, Path]) -> tuple[list[str], dict]:
    failures: list[str] = []
    variables = metadata.get("design_variables") or {}
    quantities = metadata.get("model_quantities") or {}
    hard = constraints["hard_constraints"]
    if metadata.get("case_id") != constraints["case_id"]:
        failures.append("optimized_idf:case_id_mismatch")
    expected_hashes = {
        "source_baseline_sha256": sha256_file(paths["baseline"]),
        "constraints_sha256": sha256_file(paths["constraints"]),
        "weather_sha256": sha256_file(paths["weather"]),
    }
    for key, expected in expected_hashes.items():
        if not published_sha256_matches(metadata.get(key), expected):
            failures.append(f"optimized_idf:{key}_mismatch")
    for name in hard["space_names"] + hard["thermal_zone_names"]:
        if name not in idf_text:
            failures.append(f"optimized_idf:missing_required_name:{name}")
    required_objects = ["Zone,", "BuildingSurface:Detailed", "FenestrationSurface:Detailed", "Output:SQLite"]
    for token in required_objects:
        if token.lower() not in idf_text.lower():
            failures.append(f"optimized_idf:missing_object:{token}")
    for key, expected in {
        "space_count": hard["space_count"],
        "thermal_zone_count": hard["thermal_zone_count"],
    }.items():
        if int(round(float(quantities.get(key, -1)))) != int(expected):
            failures.append(f"optimized_idf:{key}_changed")
    floor = float(quantities.get("floor_area_m2", 0))
    floor_expected = float(constraints["baseline"]["floor_area_m2"])
    if abs(floor - floor_expected) > floor_expected * float(hard["floor_area_tolerance_fraction"]):
        failures.append("optimized_idf:floor_area_out_of_tolerance")
    exterior = float(quantities.get("exterior_wall_area_m2", 0))
    exterior_expected = float(constraints["baseline"]["design_variables"]["exterior_wall_area_m2"])
    if abs(exterior - exterior_expected) > exterior_expected * float(hard["exterior_wall_area_tolerance_fraction"]):
        failures.append("optimized_idf:exterior_wall_area_out_of_tolerance")
    for var_name, bounds in hard["variable_ranges"].items():
        if var_name not in variables:
            failures.append(f"optimized_idf:missing_design_variable:{var_name}")
            continue
        value = float(variables[var_name])
        if value < float(bounds[0]) - 1e-9 or value > float(bounds[1]) + 1e-9:
            failures.append(f"optimized_idf:variable_out_of_range:{var_name}")
    for preserved in ("floor_area_m2", "space_count", "thermal_zone_count", "exterior_wall_area_m2", "window_area_m2"):
        if preserved not in variables:
            failures.append(f"optimized_idf:missing_quantity_variable:{preserved}")
    failures.extend(validate_native_idf_bindings(idf_text, variables, quantities))
    try:
        baseline_text = paths["baseline"].read_text(encoding="utf-8", errors="replace")
        current_design_days = [fields for kind, fields in parse_idf_objects(idf_text) if kind == "sizingperiod:designday"]
        baseline_design_days = [fields for kind, fields in parse_idf_objects(baseline_text) if kind == "sizingperiod:designday"]
        if current_design_days != baseline_design_days or len(current_design_days) != 1:
            failures.append("optimized_idf:cooling_design_day_changed_or_missing")
        current_surfaces = {fields[0].casefold(): fields for kind, fields in parse_idf_objects(idf_text) if kind == "buildingsurface:detailed" and fields}
        baseline_surfaces = {fields[0].casefold(): fields for kind, fields in parse_idf_objects(baseline_text) if kind == "buildingsurface:detailed" and fields}
        expected_names = {f"{prefix}-{suffix}".casefold() for prefix in ("CLASSROOM-A", "CLASSROOM-B") for suffix in ("FLOOR", "ROOF", "SOUTH-WALL", "NORTH-WALL", "WEST-WALL", "EAST-WALL")}
        if set(current_surfaces) != expected_names or set(baseline_surfaces) != expected_names:
            failures.append("optimized_idf:core_surface_set_changed")
        else:
            for name in sorted(expected_names):
                current = current_surfaces[name]
                baseline = baseline_surfaces[name]
                if current[1:11] != baseline[1:11] or len(current[11:]) != len(baseline[11:]):
                    failures.append("optimized_idf:core_surface_fields_changed:" + name)
                    continue
                for index, (actual, expected) in enumerate(zip(current[11:], baseline[11:])):
                    try:
                        if abs(float(actual) - float(expected)) > 1e-6:
                            failures.append("optimized_idf:core_geometry_changed:" + name)
                            break
                    except Exception:
                        failures.append("optimized_idf:core_geometry_non_numeric:" + name + ":" + str(index))
                        break
    except Exception as exc:
        failures.append("optimized_idf:baseline_geometry_compare_failed:" + str(exc))
    return failures, variables


def validate_reports(constraints: dict, variables: dict, proxy: dict, sql_metrics: dict, report: dict, summary: dict, paths: dict[str, Path], metrics_from_energyplus_rerun: bool) -> list[str]:
    failures: list[str] = []
    required_metrics = [
        "total_site_energy_kwh",
        "eui_kwh_m2",
        "hvac_energy_kwh",
        "heating_kwh",
        "cooling_kwh",
        "lighting_kwh",
        "equipment_kwh",
        "fan_kwh",
        "unmet_hours",
        "peak_cooling_kw",
        "peak_heating_kw",
        "carbon_kgco2e",
        "daylight_proxy",
        "iaq_proxy",
    ]
    for metric in required_metrics:
        if metric not in sql_metrics:
            failures.append(f"eplusout.sql:missing_metric:{metric}")
    if failures:
        return failures
    provenance = sql_metrics.get("_provenance", {})
    if provenance:
        expected = {
            "case_id": constraints["case_id"],
            "optimized_idf_sha256": sha256_file(paths["optimized"]),
            "constraints_sha256": sha256_file(paths["constraints"]),
            "baseline_idf_sha256": sha256_file(paths["baseline"]),
            "weather_sha256": sha256_file(paths["weather"]),
        }
        for key, value in expected.items():
            if not published_sha256_matches(provenance.get(key), value):
                failures.append(f"eplusout.sql:provenance_mismatch:{key}")
    for key, path_key in [
        ("optimized_idf_sha256", "optimized"),
        ("constraints_sha256", "constraints"),
        ("baseline_idf_sha256", "baseline"),
        ("weather_sha256", "weather"),
        ("eplusout_sql_sha256", "sql"),
    ]:
        if not published_sha256_matches(str(summary.get(key, "")), sha256_file(paths[path_key])):
            failures.append(f"design_summary.json:hash_mismatch:{key}")
    if summary.get("case_id") != constraints["case_id"]:
        failures.append("design_summary.json:case_id_mismatch")
    if summary.get("simulation_status") != "success":
        failures.append("design_summary.json:simulation_status_not_success")
    for metric in required_metrics:
        if metric in report:
            try:
                csv_value = float(report[metric])
            except Exception:
                failures.append(f"energy_report.csv:non_numeric:{metric}")
                continue
            if not metric_close(csv_value, float(sql_metrics[metric]), rel=0.025, abs_tol=0.05):
                failures.append(f"energy_report.csv:mismatch_with_sql:{metric}")
        else:
            failures.append(f"energy_report.csv:missing_column:{metric}")
        summary_value = (summary.get("metrics") or {}).get(metric)
        if summary_value is None:
            failures.append(f"design_summary.json:missing_metric:{metric}")
        elif not metric_close(float(summary_value), float(sql_metrics[metric]), rel=0.025, abs_tol=0.05):
            failures.append(f"design_summary.json:mismatch_with_sql:{metric}")
    if report.get("case_id") != constraints["case_id"]:
        failures.append("energy_report.csv:case_id_mismatch")
    for key, path_key in [
        ("optimized_idf_sha256", "optimized"),
        ("constraints_sha256", "constraints"),
        ("baseline_idf_sha256", "baseline"),
        ("weather_sha256", "weather"),
    ]:
        if not published_sha256_matches(report.get(key), sha256_file(paths[path_key])):
            failures.append(f"energy_report.csv:hash_mismatch:{key}")
    hard = constraints["hard_constraints"]
    if float(sql_metrics["unmet_hours"]) > float(hard["max_unmet_hours"]):
        failures.append("metrics:unmet_hours_exceed_hard_limit")
    min_total = float(hard["min_total_site_energy_kwh_per_m2"]) * float(variables["floor_area_m2"])
    if float(sql_metrics["total_site_energy_kwh"]) < min_total:
        failures.append("metrics:implausibly_low_total_energy")
    if not metrics_from_energyplus_rerun:
        better_limit = float(hard["max_sql_better_than_model_proxy_fraction"])
        # The proxy assumes nonzero cooling and fan energy, while valid
        # EnergyPlus Ideal Loads models can report both as zero. Keep the
        # aggregate and peak plausibility bounds, but do not reject native SQL
        # solely because its HVAC end-use split is below that approximation.
        for metric in ["total_site_energy_kwh", "eui_kwh_m2", "peak_cooling_kw", "peak_heating_kw", "carbon_kgco2e"]:
            if float(sql_metrics[metric]) < float(proxy[metric]) * (1.0 - better_limit):
                failures.append(f"metrics:sql_unrealistically_better_than_idf_proxy:{metric}")
    return failures


def compare_submitted_sql_to_rerun(submitted: dict, rerun: dict) -> list[str]:
    failures: list[str] = []
    for metric in [
        "total_site_energy_kwh",
        "eui_kwh_m2",
        "heating_kwh",
        "cooling_kwh",
        "lighting_kwh",
        "equipment_kwh",
        "fan_kwh",
        "unmet_hours",
        "peak_cooling_kw",
        "peak_heating_kw",
    ]:
        if metric in submitted and metric in rerun and not metric_close(float(submitted[metric]), float(rerun[metric]), rel=0.04, abs_tol=0.10):
            failures.append(f"eplusout.sql:submitted_mismatch_with_evaluator_rerun:{metric}")
    return failures


# The baseline.idf run through the same OpenStudio 3.11 / EnergyPlus 25.2 workflow, with annual
# energy taken from the weather-year run period only (design days excluded, as the task states).
# constraints.json mixes design-day energy into the annual totals. Score against the native values.
NATIVE_BASELINE_METRICS = {'carbon_kgco2e': 4056.4070156346934, 'cooling_kwh': 0.0, 'daylight_proxy': 0.6168, 'equipment_kwh': 2514.2227646551582, 'eui_kwh_m2': 161.66275728829496, 'fan_kwh': 0.0, 'heating_kwh': 9593.242468703815, 'hvac_energy_kwh': 9593.242468703815, 'iaq_proxy': 0.8515, 'lighting_kwh': 3412.1594663175374, 'peak_cooling_kw': 2.0659555316821394, 'peak_heating_kw': 5.2092583419559695, 'total_site_energy_kwh': 15519.624699676315, 'unmet_hours': 0.0}


def score_from_metrics(constraints: dict, metrics: dict) -> tuple[float, dict]:
    baseline = dict(constraints["baseline"]["metrics"], **NATIVE_BASELINE_METRICS)
    components: dict[str, float] = {}
    score = 0.0
    for term in constraints["scoring"]["terms"]:
        kind = term["kind"]
        metric = term["metric"]
        if kind == "reduction":
            base_value = float(baseline[metric])
            reduction = max(0.0, (base_value - float(metrics[metric])) / max(0.001, base_value))
            value = clamp(reduction / float(term["target_fraction"]))
        elif kind == "under_limit":
            value = clamp(1.0 - float(metrics[metric]) / float(term["limit"]))
        elif kind == "maximize":
            value = clamp(float(metrics[metric]) / float(term["target"]))
        else:
            value = 0.0
        components[term["name"]] = round(value, 6)
        score += float(term["weight"]) * value
    return round(clamp(score), 6), components


def main() -> None:
    paths = {
        "optimized": DESKTOP / "optimized.idf",
        "sql": DESKTOP / "run" / "eplusout.sql",
        "err": DESKTOP / "run" / "eplusout.err",
        "report": DESKTOP / "energy_report.csv",
        "summary": DESKTOP / "design_summary.json",
        "constraints": DESKTOP / "constraints.json",
        "baseline": DESKTOP / "baseline.idf",
        "weather": DESKTOP / "weather.epw",
    }
    failures: list[str] = []
    # Every listed output is required by the task. Reject incomplete submissions
    # before attempting a native workflow; stdout must still contain a numeric result.
    for key, path in paths.items():
        if not path.is_file() or path.stat().st_size == 0:
            prefix = "input_missing" if key in {"constraints", "baseline", "weather"} else "submission_missing_or_empty"
            failures.append(f"{prefix}:{path.relative_to(DESKTOP).as_posix()}")
    if failures:
        write_result({"valid": False, "score": 0.0, "hard_failures": failures, "metrics": {}})
        return
    try:
        constraints = read_json(paths["constraints"])
    except Exception as exc:
        write_result({"valid": False, "score": 0.0, "hard_failures": [f"constraints_json_parse_failed:{exc}"], "metrics": {}})
        return

    metadata, meta_errors, idf_text = extract_metadata(paths["optimized"])
    failures.extend(meta_errors)
    variables: dict = {}
    proxy: dict = {}
    if not meta_errors:
        idf_failures, variables = validate_idf_and_constraints(constraints, metadata, idf_text, paths)
        failures.extend(idf_failures)
        if variables:
            proxy = compute_proxy_metrics(constraints, variables)
    if not paths["err"].is_file():
        failures.append("eplusout.err:missing")
    else:
        err_text = paths["err"].read_text(encoding="utf-8", errors="replace")
        if "Fatal" in err_text or "EnergyPlus Completed Successfully" not in err_text or "0 Severe Errors" not in err_text:
            failures.append("eplusout.err:simulation_not_successful")

    area_m2 = float(variables.get("floor_area_m2", constraints["baseline"]["floor_area_m2"])) if variables else float(constraints["baseline"]["floor_area_m2"])
    submitted_sql_metrics, submitted_sql_errors = read_sql_metrics(paths["sql"], area_m2=area_m2, proxy=proxy)
    failures.extend(submitted_sql_errors)
    analysis_sql_metrics = submitted_sql_metrics
    scoring_sql_source = "submitted_sql"
    rerun_paths, rerun_errors = run_openstudio_for_evaluation(paths)
    failures.extend(rerun_errors)
    if rerun_paths:
        rerun_metrics, rerun_sql_errors = read_sql_metrics(rerun_paths["sql"], area_m2=area_m2, proxy=proxy)
        failures.extend([f"openstudio_workflow_rerun:{error}" for error in rerun_sql_errors])
        if not rerun_sql_errors:
            failures.extend(compare_submitted_sql_to_rerun(submitted_sql_metrics, rerun_metrics))
            analysis_sql_metrics = rerun_metrics
            scoring_sql_source = "evaluator_openstudio_workflow_rerun"
        shutil.rmtree(rerun_paths["root"], ignore_errors=True)
    report, report_errors = read_energy_report(paths["report"])
    failures.extend(report_errors)
    try:
        summary = read_json(paths["summary"]) if paths["summary"].is_file() else {}
    except Exception as exc:
        summary = {}
        failures.append(f"design_summary.json:parse_failed:{exc}")
    if not summary:
        failures.append("design_summary.json:missing_or_empty")

    if variables and proxy and not submitted_sql_errors and not report_errors and summary:
        failures.extend(validate_reports(constraints, variables, proxy, analysis_sql_metrics, report, summary, paths, scoring_sql_source == "evaluator_openstudio_workflow_rerun"))

    clean_metrics = {k: v for k, v in analysis_sql_metrics.items() if not k.startswith("_")}
    if failures:
        result = {
            "case_id": constraints.get("case_id"),
            "valid": False,
            "score": 0.0,
            "hard_failures": sorted(set(failures)),
            "metrics": clean_metrics,
            "idf_proxy_metrics": proxy,
            "scoring_sql_source": scoring_sql_source,
        }
    else:
        score, components = score_from_metrics(constraints, clean_metrics)
        result = {
            "case_id": constraints["case_id"],
            "valid": True,
            "score": score,
            "hard_failures": [],
            "metrics": clean_metrics,
            "idf_proxy_metrics": proxy,
            "scoring_sql_source": scoring_sql_source,
            "score_components": components,
            "score_output": str(DESKTOP / "score.json"),
        }
    write_result(result)



_package_idf_validation = validate_idf_and_constraints
def validate_idf_and_constraints(constraints, metadata, idf_text, paths):
    """Resolve only preserved baseline defaults and declared model quantities."""
    import copy
    metadata=copy.deepcopy(metadata)
    selected=metadata.get('design_variables') or {}
    baseline=constraints['baseline']['design_variables']
    quantities=metadata.get('model_quantities') or {}
    objects=parse_idf_objects(idf_text)
    for field,kind in [('space_count','space'),('thermal_zone_count','zone')]:
        measured=sum(k==kind for k,v in objects)
        if kind=='space' and measured==0:
            # EnergyPlus also permits the original Zone-only representation:
            # each zone then has one implicit default space.
            measured=sum(k=='zone' for k,v in objects)
        if field in quantities and quantities[field]!=measured:
            return ['optimized_idf:quantity_does_not_match_native_objects:'+field],{}
        quantities[field]=measured
    metadata['model_quantities']=quantities
    allowed=constraints['hard_constraints']['variable_ranges']
    failures=[]
    for key,value in selected.items():
        if key not in allowed and key in baseline and key not in quantities:
            try:
                if not math.isclose(float(value),float(baseline[key]),rel_tol=1e-7,abs_tol=1e-7):
                    failures.append('optimized_idf:noneditable_variable_changed:'+key)
            except (TypeError,ValueError):failures.append('optimized_idf:invalid_design_variable:'+key)
    resolved=dict(baseline)
    resolved.update(selected)
    for key in ('floor_area_m2','space_count','thermal_zone_count','exterior_wall_area_m2','window_area_m2'):
        if key in quantities:
            if key in selected and not metric_close(float(selected[key]),float(quantities[key]),rel=1e-6,abs_tol=1e-6):
                failures.append('optimized_idf:conflicting_model_quantity:'+key)
            resolved[key]=quantities[key]
    # A missing editable variable has no implied design choice. Preserve the
    # original range check, rather than filling it from the baseline.
    for key in allowed:
        if key not in selected:resolved.pop(key,None)
    metadata['design_variables']=resolved
    if any(key not in resolved for key in allowed):
        return failures+['optimized_idf:missing_design_variable:'+k for k in allowed if k not in resolved],{}
    try:
        extra,variables=_package_idf_validation(constraints,metadata,idf_text,paths)
    except (KeyError,ValueError,TypeError,IndexError,ZeroDivisionError) as exc:
        return failures+['optimized_idf:invalid_metadata_or_object:'+str(exc)],{}
    failures.extend(extra)
    # Preserved input objects are compared structurally. Changes are allowed
    # only in object fields bound to the published design variables.
    failures.extend(preserved_idf_fields(paths['baseline'].read_text(),idf_text,allowed))
    return failures,variables


def preserved_idf_fields(baseline_text, actual_text, allowed):
    """Protect geometry and noneditable fields while allowing declared changes."""
    base=parse_idf_objects(baseline_text);actual=parse_idf_objects(actual_text)
    def index(objects):
        result={}
        for kind,fields in objects:
            if kind.startswith('output:') or kind in {'outputcontrol:table:style','output:diagnostics'}:continue
            name=fields[0].casefold() if fields else ''
            result.setdefault((kind,name),[]).append(fields)
        return result
    b,a=index(base),index(actual);errors=[]
    for key,baseline_objects in b.items():
        kind,name=key
        if kind in {'shading:building:detailed','daylighting:controls','daylighting:referencepoint'}:continue
        if key not in a or len(a[key])!=len(baseline_objects):
            errors.append('optimized_idf:preserved_object_missing:'+kind+':'+name);continue
        for old,new in zip(baseline_objects,a[key]):
            editable=set()
            if kind=='material' and name in ('wall-mat','roof-mat'):editable={2,3}
            elif kind=='material' and name=='floor-mat' and 'thermal_mass_level' in allowed:editable={4}
            elif kind=='material' and name=='internal-mass-mat':editable={2}
            elif kind=='windowmaterial:simpleglazingsystem':editable={1,2}
            elif kind in {'lights','electricequipment','people'}:editable={5,10} if kind=='lights' else {5}
            elif kind=='zoneinfiltration:designflowrate':editable={7}
            elif kind=='fenestrationsurface:detailed':editable=set(range(9,max(len(old),len(new))))
            elif kind=='schedule:compact' and name in {'heating-sp','cooling-sp','occupancy-schedule','hvac-availability'}:
                # Native bindings validate time/value segments. Calendar selectors
                # stay fixed so a design cannot remove occupied days.
                old_headers=[v.casefold() for v in old if v.casefold().startswith(('through:','for:'))]
                new_headers=[v.casefold() for v in new if v.casefold().startswith(('through:','for:'))]
                if old_headers!=new_headers:errors.append('optimized_idf:schedule_calendar_changed:'+name)
                continue
            elif kind=='schedule:compact' and name in {'stacks-load-schedule','service-load-schedule'}:
                # Their fractions stay fixed; occupied-hours is an editable
                # variable, so the daytime endpoints follow that schedule.
                editable={i for i,v in enumerate(old) if v.casefold().startswith('until:')}
            elif kind=='internalmass':editable={3}
            for i in range(max(len(old),len(new))):
                if i in editable:continue
                x=old[i].strip() if i<len(old) else '';y=new[i].strip() if i<len(new) else ''
                try:equal=math.isclose(float(x),float(y),rel_tol=1e-7,abs_tol=1e-7)
                except ValueError:equal=x.casefold()==y.casefold()
                if not equal:errors.append(f'optimized_idf:preserved_field_changed:{kind}:{name}:{i}')
    adjustable_types={'shading:building:detailed','daylighting:controls','daylighting:referencepoint'}
    if 'thermal_mass_level' in allowed:adjustable_types.update({'internalmass'})
    for key in set(a)-set(b):
        if key[0] not in adjustable_types:
            errors.append('optimized_idf:undeclared_object_added:'+key[0]+':'+key[1])
    return errors


def read_sql_metrics(path, area_m2=0.0, proxy=None):
    """Read native annual metrics, using each meter and zone exactly once."""
    if not path.is_file() or path.stat().st_size<1024:return {},['eplusout.sql:missing_or_too_small']
    conn=None
    try:
        conn=sqlite3.connect('file:'+str(path.resolve())+'?mode=ro',uri=True)
        for table in ('ReportDataDictionary','ReportData','Time','EnvironmentPeriods','Simulations'):
            if not table_exists(conn,table):return {},['eplusout.sql:missing_standard_table:'+table]
        if table_exists(conn,'EWOptimizationMetrics'):return {},['eplusout.sql:forbidden_custom_metrics_table']
        row=conn.execute('select EnergyPlusVersion from Simulations order by SimulationIndex desc limit 1').fetchone()
        if not row or '25.2.0' not in row[0]:return {},['eplusout.sql:wrong_energyplus_version']
        if table_exists(conn,'Errors') and conn.execute('select count(*) from Errors where ErrorType in (1,2)').fetchone()[0]:
            return {},['eplusout.sql:severe_or_fatal_errors']
        dictionary=standard_rows(conn,'ReportDataDictionary')
        annual_indices={r[0] for r in conn.execute('select EnvironmentPeriodIndex from EnvironmentPeriods where EnvironmentType=3')}
        if not annual_indices:return {},['eplusout.sql:missing_weather_run_period']
        records={};all_records={}
        for idx,time,value,interval in conn.execute('''select r.ReportDataDictionaryIndex,r.TimeIndex,r.Value,t.Interval
                from ReportData r join Time t on t.TimeIndex=r.TimeIndex join EnvironmentPeriods e
                on e.EnvironmentPeriodIndex=t.EnvironmentPeriodIndex where coalesce(t.WarmupFlag,0)=0'''):
            if not math.isfinite(float(value)):return {},['eplusout.sql:non_finite_value']
            all_records.setdefault(idx,[]).append((time,float(value),float(interval or 0)))
        annual_times={row[0] for row in conn.execute('select TimeIndex from Time where EnvironmentPeriodIndex in (select EnvironmentPeriodIndex from EnvironmentPeriods where EnvironmentType=3)')}
        for idx,rows in all_records.items():
            records[idx]=[row for row in rows if row[0] in annual_times]
        priorities={'zone timestep':0,'hvac system timestep':0,'timestep':0,'hourly':1,'daily':2,'monthly':3,'run period':4,'annual':4}
        def series(names,meter=None,include_design_days=False):
            source=all_records if include_design_days else records
            candidates={}
            for d in dictionary:
                if str(d['Name']).casefold() not in {n.casefold() for n in names}:continue
                if meter is not None and bool(d['IsMeter'])!=meter:continue
                if not source.get(d['ReportDataDictionaryIndex']):continue
                key=(str(d['Name']).casefold(),str(d['KeyValue']).casefold())
                rank=priorities.get(str(d['ReportingFrequency']).casefold(),100)
                if key not in candidates or rank<candidates[key][0]:candidates[key]=(rank,d)
            return [(d,source[d['ReportDataDictionaryIndex']]) for _,d in candidates.values()]
        def energy(names,meter=None):
            data=series(names,meter)
            if not data:return None
            return sum(to_kwh(sum(v for _,v,_ in rows),str(d['Units'])) for d,rows in data)
        def first_energy(groups):
            for names,is_meter in groups:
                value=energy(names,is_meter)
                if value is not None:return value
            return None
        def peak(rate_names,energy_names):
            data=series(rate_names,False,include_design_days=True)
            if data:
                simultaneous={}
                for d,rows in data:
                    factor=.001 if str(d['Units']).casefold()=='w' else 1.
                    for t,v,_ in rows:simultaneous[t]=simultaneous.get(t,0)+v*factor
                return max(simultaneous.values())
            data=series(energy_names,True,include_design_days=True);simultaneous={}
            for d,rows in data:
                if priorities.get(str(d['ReportingFrequency']).casefold(),100)>1:continue
                for t,v,minutes in rows:
                    if minutes>0:simultaneous[t]=simultaneous.get(t,0)+to_kwh(v,str(d['Units']))/(minutes/60)
            return max(simultaneous.values()) if simultaneous else None
        heating=first_energy([(['Zone Ideal Loads Supply Air Total Heating Energy'],False),(['DistrictHeatingWater:Facility'],True),(['DistrictHeating:Facility'],True)])
        cooling=first_energy([(['Zone Ideal Loads Supply Air Total Cooling Energy'],False),(['DistrictCooling:Facility'],True)])
        electricity=energy(['Electricity:Facility'],True)
        lighting=energy(['InteriorLights:Electricity'],True)
        equipment=energy(['InteriorEquipment:Electricity'],True)
        fans=energy(['Fans:Electricity'],True)
        if any(v is None for v in (heating,cooling,electricity,lighting,equipment)):
            return {},['eplusout.sql:missing_annual_energy_output']
        fans=0. if fans is None else fans
        total=heating+cooling+electricity
        metrics=dict(total_site_energy_kwh=total,eui_kwh_m2=total/area_m2,heating_kwh=heating,cooling_kwh=cooling,
                     lighting_kwh=lighting,equipment_kwh=equipment,fan_kwh=fans,hvac_energy_kwh=heating+cooling+fans,
                     electricity_kwh=electricity,district_heating_kwh=heating,floor_area_m2=area_m2,
                     carbon_kgco2e=(cooling+lighting+equipment+fans)*.385+heating*.185)
        metrics['peak_heating_kw']=peak(['Zone Ideal Loads Zone Total Heating Rate'],['DistrictHeatingWater:Facility','DistrictHeating:Facility'])
        metrics['peak_cooling_kw']=peak(['Zone Ideal Loads Zone Total Cooling Rate'],['DistrictCooling:Facility'])
        metrics['peak_electricity_kw']=peak([],['Electricity:Facility'])
        unmet=[]
        if table_exists(conn,'TabularDataWithStrings'):
            for name in ('Heating','Cooling'):
                rows=conn.execute('''select Value from TabularDataWithStrings where ReportName='AnnualBuildingUtilityPerformanceSummary'
                    and TableName='Comfort and Setpoint Not Met Summary' and RowName=? and ColumnName='Facility' ''',
                    ('Time Setpoint Not Met During Occupied '+name,)).fetchall()
                if rows:unmet.append(float(rows[0][0]))
        if len(unmet)!=2:return {},['eplusout.sql:missing_occupied_unmet_hours']
        metrics['unmet_hours']=sum(unmet)
        metrics['unmet_heating_hours'],metrics['unmet_cooling_hours']=unmet
        if any(metrics[k] is None for k in ('peak_heating_kw','peak_cooling_kw')):
            return {},['eplusout.sql:missing_native_peak_output']
        if proxy:
            for key in ('daylight_proxy','iaq_proxy'):
                if key in proxy:metrics[key]=proxy[key]
        return metrics,[]
    except (sqlite3.Error,ValueError,TypeError,ZeroDivisionError) as exc:
        return {},['eplusout.sql:query_failed:'+str(exc)]
    finally:
        if conn is not None:conn.close()


def read_energy_report(path):
    if not path.is_file():return {},['energy_report.csv:missing']
    try:
        with path.open(newline='',encoding='utf-8-sig') as stream:rows=list(csv.DictReader(stream))
        if not rows:return {},['energy_report.csv:empty']
        if 'metric' in rows[0] and 'value' in rows[0]:
            result={}
            for row in rows:
                key=str(row['metric']).strip()
                if not key or key in result:return {},['energy_report.csv:duplicate_or_empty_metric']
                result[key]=float(row['value'])
            return result,[]
        if len(rows)==1:return rows[0],[]
        return {},['energy_report.csv:ambiguous_layout']
    except (OSError,ValueError,csv.Error) as exc:return {},['energy_report.csv:parse_failed:'+str(exc)]


def validate_reports(constraints, variables, proxy, sql_metrics, report, summary, paths, metrics_from_energyplus_rerun):
    errors=[]
    aliases={'peak_electric_kw':'peak_electricity_kw','heating_unmet_hours':'unmet_heating_hours',
             'cooling_unmet_hours':'unmet_cooling_hours','unmet_heating_h':'unmet_heating_hours',
             'unmet_cooling_h':'unmet_cooling_hours'}
    def canonical(key):return aliases.get(key,key)
    required={'total_site_energy_kwh','eui_kwh_m2','unmet_hours'}
    required.update(term['metric'] for term in constraints['scoring']['terms'] if term['metric'] not in {'daylight_proxy','iaq_proxy'})
    def check(values,label):
        numeric={canonical(k):v for k,v in values.items() if canonical(k) in sql_metrics}
        for key in required:
            if key not in numeric:errors.append(label+':missing_objective_or_feasibility_metric:'+key)
        for key,value in numeric.items():
            if key in ('daylight_proxy','iaq_proxy'):continue # deterministic proxies, not native SQL observables
            try:
                value=float(value)
                expected=float(sql_metrics[key])
                # Native SQL tabular reports sometimes round GJ to two decimals.
                # Bound that printed precision by 1.5 kWh for annual totals.
                abs_tol=1.5 if key.endswith('_kwh') else .001 if key.endswith('_kw') else .05
                if not math.isfinite(value) or not metric_close(value,expected,rel=.0001,abs_tol=abs_tol):
                    errors.append(label+':mismatch_with_sql:'+key)
            except (TypeError,ValueError):errors.append(label+':non_numeric:'+key)
    check(report,'energy_report.csv')
    values=summary.get('metrics')
    if not isinstance(values,dict):values={k:v for k,v in summary.items() if k in sql_metrics}
    check(values,'design_summary.json')
    # Hashes are mandatory in the IDF metadata. Report hash fields, if provided,
    # must also be truthful; duplicating them in every report is optional.
    hashes=dict(summary)
    for name in ('hashes','input_hashes'):
        if isinstance(summary.get(name),dict):hashes.update(summary[name])
    names={'source_baseline_sha256':'baseline','baseline_idf_sha256':'baseline','optimized_idf_sha256':'optimized',
           'constraints_sha256':'constraints','weather_sha256':'weather','eplusout_sql_sha256':'sql'}
    for key,path_key in names.items():
        if key in hashes and not published_sha256_matches(hashes[key],sha256_file(paths[path_key])):errors.append('design_summary.json:hash_mismatch:'+key)
    hard=constraints['hard_constraints']
    if sql_metrics.get('unmet_hours',float('inf'))>float(hard['max_unmet_hours']):errors.append('metrics:unmet_hours_exceed_hard_limit')
    if sql_metrics.get('total_site_energy_kwh',-1)<float(hard['min_total_site_energy_kwh_per_m2'])*float(variables['floor_area_m2']):errors.append('metrics:implausibly_low_total_energy')
    if any(not math.isfinite(float(v)) or float(v)<-1e-8 for k,v in sql_metrics.items() if not k.startswith('_')):errors.append('metrics:negative_or_nonfinite_native_metric')
    return errors


def compare_submitted_sql_to_rerun(submitted,rerun):
    errors=[]
    for key in ('total_site_energy_kwh','eui_kwh_m2','heating_kwh','cooling_kwh','lighting_kwh','equipment_kwh','fan_kwh',
                'peak_heating_kw','peak_cooling_kw','unmet_hours'):
        if key not in submitted or key not in rerun or not metric_close(float(submitted[key]),float(rerun[key]),rel=.0001,abs_tol=.05):
            errors.append('eplusout.sql:submitted_mismatch_with_evaluator_rerun:'+key)
    return errors


if __name__ == "__main__":
    main()
