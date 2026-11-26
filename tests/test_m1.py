"""Verification tests for the M1 thermal model and normal CLI entry point."""

from dataclasses import asdict, replace
import json
from math import sqrt
import os
from pathlib import Path
import subprocess
import sys

import pytest

from analysis.config import load_config
from analysis.model import (
    OperatingPointError, Passage, core_conductance, fin_efficiency,
    operating_point, spreading_resistance, teertstra_nusselt, thermal_point,
)
from analysis.study import benchmarks, guard, run_study

CONFIG = Path(__file__).resolve().parents[1] / "analysis/configs/m1_v1.json"


@pytest.fixture(scope="module")
def config():
    return load_config(CONFIG)


@pytest.fixture(scope="module")
def study(config):
    return run_study(config)


def test_closed_form_references(config):
    results = benchmarks(config.air_at(303.15))
    reference = {
        "slab_heat_w": 512.5, "parallel_plate_drop_pa": 4.625,
        "rectangular_developed_drop_pa": 5.107885902,
    }
    for name, exact in reference.items():
        assert results[name]["prediction"] == pytest.approx(exact, rel=0.01)


def test_entry_correlation_in_original_dimensionless_form(config):
    air = config.air_at(303.15)
    passage = Passage(0.003, 0.020, 0.075, 3, 0)
    velocity = 2.5
    scale = sqrt(passage.short_m * passage.long_m)
    reynolds = air.density_kg_m3 * velocity * scale / air.viscosity_pa_s
    l_plus = passage.length_m / (scale * reynolds)
    fanning_re_exact = 80.16872983 / 4 * (scale / passage.dh_m)**2
    apparent = sqrt(fanning_re_exact**2 + (3.44 / sqrt(l_plus))**2)
    exact = 4 * apparent / reynolds * passage.length_m / scale * air.density_kg_m3 * velocity**2 / 2
    _, predicted, _ = passage.pressure_terms(velocity * passage.area_m2, air)
    assert predicted == pytest.approx(exact, rel=0.001)
    assert passage.pressure_drop(0, air) == 0
    assert passage.pressure_drop(1e-4, air) < passage.pressure_drop(2e-4, air)


def test_fin_and_mass_capacity_limits(config):
    assert fin_efficiency(0) == 1
    assert fin_efficiency(1e-6) == pytest.approx(1)
    assert fin_efficiency(20) == pytest.approx(0.05)
    assert teertstra_nusselt(0, 0.71) == 0
    flow = 1e-9
    air = config.air_at(303.15)
    capacity = air.density_kg_m3 * flow * air.cp_j_kgk
    conductance, _, _, _, _ = core_conductance(config.geometry, air, flow, config.solid)
    assert conductance == pytest.approx(capacity, rel=1e-6)
    aggressive = replace(config.solid, airside_factor=100)
    conductance, _, _, _, limited = core_conductance(config.geometry, air, flow, aggressive)
    assert conductance <= capacity and limited


def test_spreading_full_source_and_mode_convergence(config, study):
    geometry = replace(config.geometry, source_length_m=config.geometry.length_m,
                       source_width_m=config.geometry.width_m)
    assert spreading_resistance(geometry, 167, 1.5) == 0
    series = study[0]["spreading_convergence_k_w"]
    assert 0 < series["40"] < series["80"] < series["160"]
    assert series["80"] == pytest.approx(series["160"], rel=0.001)
    # For a nonuniform source, better conduction lowers the modal resistance.
    assert spreading_resistance(config.geometry, 300, 1.5) < spreading_resistance(config.geometry, 150, 1.5)


def test_operating_point_conserves_pressure_and_flow(config, study):
    flow = study[0]["flow"]
    assert flow["fan_total_pa"] == pytest.approx(flow["system_total_pa"], abs=1e-6)
    assert flow["branch_pressure_residual_pa"] <= 1e-6
    assert flow["total_flow_m3_s"] == pytest.approx(flow["core_flow_m3_s"] + flow["bypass_flow_m3_s"], abs=1e-9)
    sealed = replace(config.geometry, tip_gap_m=0, side_clearance_m=0)
    sealed_flow = operating_point(sealed, config.air_at(303.15), config.fan, config.losses)
    assert sealed_flow["bypass_flow_m3_s"] == 0
    assert sealed_flow["core_flow_m3_s"] > flow["core_flow_m3_s"]
    with pytest.raises(OperatingPointError, match="ends before"):
        operating_point(config.geometry, config.air_at(303.15), config.fan, replace(config.losses, jet_k=0.8))


def test_thermal_conservation_and_parasitic_limit(config, study):
    summary = study[0]
    point = summary["thermal"]["20"]
    assert point["core_heat_w"] + point["parasitic_heat_w"] == pytest.approx(20, abs=1e-6)
    assert point["core_capacity_utilization"] <= 1
    assert point["core_outlet_k"] <= point["mean_fin_base_k"] <= point["source_k"]
    absent = thermal_point(
        config.geometry, config.air_at(303.15), replace(config.solid, parasitic_w_k=0),
        summary["flow"]["core_flow_m3_s"], 303.15, 20,
    )
    assert absent["parasitic_heat_w"] == 0
    assert absent["core_heat_w"] == pytest.approx(20)
    assert absent["apparent_r_k_w"] == pytest.approx(absent["main_r_k_w"])
    assert absent["rise_k"] > point["rise_k"]


@pytest.mark.parametrize(("power", "resistance"), [(20, 1.863325), (22, 38 / 22)])
def test_guard_at_worst_inlet(power, resistance):
    point = {"heater_w": power, "apparent_r_k_w": resistance,
             "source_k": 303.15 + resistance * power}
    assert guard(point)["limiting_margin_k"] == pytest.approx(0, abs=1e-5)


def test_grid_retains_nominal_geometry_for_adverse_pair(config, study):
    summary, grid, scenarios, _ = study
    adverse = next(row for row in scenarios if row["case"] == "combined-off-design")
    matching = [row for row in grid if all(row[key] == value for key, value in asdict(config.geometry).items())]
    assert len(grid) >= 12
    assert len(matching) == 1
    row = matching[0]
    assert row["package_width_m"] > row["width_m"]
    assert row["rise_20w_k"] == pytest.approx(summary["thermal"]["20"]["rise_k"])
    assert row["combined_off_design_rise_20w_k"] == pytest.approx(adverse["rise_20w_k"])


@pytest.mark.parametrize(("section", "key", "value", "match"), [
    ("geometry", "fin_count", 1, "fin_count"),
    ("geometry", "fin_count", True, "finite"),
    ("geometry", "fin_thickness_m", 0.05, "gap"),
    ("geometry", "source_length_m", 0.07, "footprint"),
    ("geometry", "tip_gap_m", -0.001, "nonnegative"),
    ("solid", "film_conductivity_w_mk", 0, "positive"),
    ("losses", "fan_flow_factor", float("nan"), "finite"),
])
def test_invalid_inputs(section, key, value, match, tmp_path):
    raw = json.loads(CONFIG.read_text())
    raw[section][key] = value
    path = tmp_path / CONFIG.name
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match=match):
        load_config(path)


@pytest.mark.parametrize("cold_font_cache", [False, True], ids=["inherited-cache", "cold-cache"])
def test_cli_rejects_invalid_config_with_diagnostic(tmp_path, cold_font_cache):
    raw = json.loads(CONFIG.read_text())
    raw["geometry"]["fin_count"] = 1
    path = tmp_path / CONFIG.name
    path.write_text(json.dumps(raw))
    output = tmp_path / "out"
    env = os.environ.copy()
    if cold_font_cache:
        font_cache = tmp_path / "matplotlib"
        font_cache.mkdir()
        env["MPLCONFIGDIR"] = str(font_cache)

    result = subprocess.run(
        [sys.executable, "-m", "analysis", "m1", "--config", str(path), "--output", str(output)],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 2
    diagnostic = json.loads(result.stderr)
    assert diagnostic["stage"] == "m1"
    assert diagnostic["status"] == "failed" and "fin_count" in diagnostic["error"]
    assert not output.exists()
    if cold_font_cache:
        assert not list(font_cache.iterdir()), "invalid input initialized Matplotlib"


def test_cli_keeps_stage_notices_separate_from_failure_json(monkeypatch, capsys):
    from analysis import __main__ as cli

    def failed_stage(config, output):
        print("Backend initialization notice", file=sys.stderr)
        raise OSError("render failed")

    monkeypatch.setattr(cli, "execute", failed_stage)
    assert cli.main(["m1"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "Backend initialization notice\n"
    assert json.loads(captured.err) == {"stage": "m1", "status": "failed", "error": "render failed"}


def test_cli_variant_and_deterministic_replay(tmp_path):
    from hashlib import sha256
    from shutil import copyfile

    raw = json.loads(CONFIG.read_text())
    raw["design_id"] = "variant"
    raw["geometry"]["fin_height_m"] = 0.034
    path = tmp_path / CONFIG.name
    path.write_text(json.dumps(raw))
    for name in (raw["fan_data"], *raw["alternative_fan_data"]):
        copyfile(CONFIG.with_name(name), path.with_name(name))
    output = tmp_path / "out"
    command = [sys.executable, "-m", "analysis", "m1", "--config", str(path), "--output", str(output)]
    checks = []
    for _ in range(2):
        subprocess.run(command, capture_output=True, text=True, check=True)
        manifest = json.loads((output / "manifest.json").read_text())
        checks.append(manifest["outputs_sha256"])
    assert checks[0] == checks[1]
    for name, expected in checks[0].items():
        assert sha256((output / name).read_bytes()).hexdigest() == expected
    summary = json.loads((output / "summary.json").read_text())
    assert summary["baseline_id"] == "variant"
    assert summary["geometry"]["fin_height_m"] == 0.034


def test_sweep_fan_alternative_uses_catalog_power(study):
    rows = study[0]["fan_comparison"]
    nominal = {row["part"]: row for row in rows if row["scenario"] == "nominal"}
    primary = nominal["Delta BFB0512HH-F00"]
    alternative = nominal["Delta BFB0512M-F00"]
    assert alternative["catalog_max_w"] < primary["catalog_max_w"]
    assert alternative["core_flow_m3_s"] < primary["core_flow_m3_s"]
    assert alternative["rise_20w_k"] > primary["rise_20w_k"]
