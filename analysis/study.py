"""M1 deterministic benchmarks, screening and scenario calculations."""

from dataclasses import asdict, replace
from itertools import product
import json
from math import hypot, pi, sqrt, tanh
from pathlib import Path

from .config import validate_geometry
from .model import (
    OperatingPointError, Passage, fin_efficiency, operating_point, slab_resistance,
    spreading_resistance, teertstra_nusselt, thermal_point,
)

PAPER_DATA = Path(__file__).with_name("configs") / "teertstra_fig7_v1.json"
GUARD_INLET_K = 303.15
GUARD_TEMPERATURE_K = 343.15
GUARD_R_K_W = 2.0


def benchmarks(air):
    def result(value, exact):
        error = abs(value - exact) / exact
        return {"prediction": value, "exact": exact, "relative_error": error, "pass": error <= 0.01}

    gap, length, velocity, viscosity = 0.003, 0.075, 2.5, 1.85e-5
    air = replace(air, viscosity_pa_s=viscosity)
    wide = Passage(gap, 100000 * gap, length, 1, 0.0)
    wide_dp = wide.pressure_terms(wide.area_m2 * velocity, air)[0]
    aspect = 0.15
    rectangular = replace(wide, long_m=gap / aspect)
    rectangular_dp = rectangular.pressure_terms(rectangular.area_m2 * velocity, air)[0]
    correction = 1 - 192 * aspect / pi**5 * sum(
        tanh(n * pi / (2 * aspect)) / n**5 for n in range(1, 400, 2)
    )
    exact_plate = 12 * viscosity * velocity * length / gap**2
    return {
        "slab_heat_w": result(5 / slab_resistance(0.006, 0.003, 205), 205 * 0.003 * 5 / 0.006),
        "parallel_plate_drop_pa": result(wide_dp, exact_plate),
        "rectangular_developed_drop_pa": result(rectangular_dp, exact_plate / correction),
    }


def literature_comparison():
    data = json.loads(PAPER_DATA.read_text())
    k_air, k_fin = data["air_k_w_mk"], data["fin_k_w_mk"]
    length, height = data["length_m"], data["fin_height_m"]
    thickness, gap = data["fin_thickness_m"], data["gap_m"]
    rows = []
    for re, observed in data["observations"]:
        nu = teertstra_nusselt(re, data["prandtl"])
        h = nu * k_air / gap
        efficiency = fin_efficiency(height * sqrt(h * 2 * (length + thickness) / (k_fin * thickness * length)))
        modeled = nu * efficiency
        rows.append({
            "modified_re": re, "published_nu_digitized": observed,
            "modeled_nu_incl_fins": modeled, "relative_difference": (modeled - observed) / observed,
        })
    rms = sqrt(sum(row["relative_difference"]**2 for row in rows) / len(rows))
    return rows, rms


def guard(thermal):
    """M1 illustrative measurement headroom, using SYS-08 maxima."""
    r = thermal["apparent_r_k_w"]
    uncertainty = hypot(2 / thermal["heater_w"], 0.05 * r)
    # Report the implied headroom in K on both axes so it can be ranked consistently.
    temperature_margin = GUARD_TEMPERATURE_K - thermal["source_k"] - 2
    resistance_margin = GUARD_R_K_W - r - uncertainty
    return {
        "temperature_margin_k": temperature_margin,
        "resistance_margin_k_w": resistance_margin,
        "limiting_margin_k": min(temperature_margin, resistance_margin * thermal["heater_w"]),
        "guard_pass": temperature_margin >= 0 and resistance_margin >= 0,
    }


def assess(config, geometry, solid, losses, inlet_k):
    air = config.air_at(inlet_k)
    flow = operating_point(geometry, air, config.fan, losses)
    thermal = {
        str(power): thermal_point(geometry, air, solid, flow["core_flow_m3_s"], inlet_k, power)
        for power in config.raw["heater_loads_w"]
    }
    warnings = []
    if geometry.gap_m / geometry.fin_height_m > 0.15:
        warnings.append("gap_to_height_outside_screening_domain")
    if flow["core_re"] > 2000:
        warnings.append("hydraulic_re_outside_screening_domain")
    if not 0.1 <= thermal["20"]["modified_re"] <= 100:
        warnings.append("modified_re_outside_correlation_range")
    if any(point["capacity_limited"] for point in thermal.values()):
        warnings.append("scenario_airside_coefficient_capped_at_capacity")
    if max(abs(flow["pressure_residual_pa"]), flow["branch_pressure_residual_pa"]) > 1e-6:
        raise ArithmeticError("pressure balance tolerance exceeded")
    if abs(flow["flow_residual_m3_s"]) > 1e-9:
        raise ArithmeticError("continuity tolerance exceeded")
    for point in thermal.values():
        if abs(point["heat_residual_w"]) > 1e-6 or point["core_capacity_utilization"] > 1 + 1e-12:
            raise ArithmeticError("thermal balance or capacity tolerance exceeded")
    return flow, thermal, warnings


def package_estimate(config, geometry, solid):
    pad = config.raw["package_allowance_m"]
    dims = (
        geometry.length_m + pad[0],
        geometry.width_m + 2 * geometry.side_clearance_m + pad[1],
        geometry.base_thickness_m + geometry.fin_height_m + geometry.tip_gap_m + pad[2],
    )
    blank = geometry.length_m * geometry.width_m * (geometry.base_thickness_m + geometry.fin_height_m)
    nominal_blank = (config.geometry.length_m * config.geometry.width_m
                     * (config.geometry.base_thickness_m + config.geometry.fin_height_m))
    estimated_cost = config.raw["fixed_allowance_usd"] + config.raw["stock_allowance_usd"] * blank / nominal_blank
    return {
        "package_length_m": dims[0], "package_width_m": dims[1], "package_height_m": dims[2],
        "fits_package_allowance": all(d <= limit for d, limit in zip(dims, (0.12, 0.10, 0.065), strict=True)),
        "fan_catalog_screen": config.fan.voltage_v <= 12 and config.fan.upper_catalog_electric_w <= 5,
        "blank_mass_kg": solid.density_kg_m3 * blank,
        "exchanger_mass_kg": solid.density_kg_m3 * geometry.volume_m3,
        "removed_stock_m3": blank - geometry.volume_m3,
        "slots": geometry.channels,
        "machining_depth_to_gap": geometry.fin_height_m / geometry.gap_m,
        "nominal_allowance_usd": estimated_cost + config.raw["free_shop_usd"],
        "paid_shop_scenario_usd": estimated_cost + config.raw["paid_shop_stress_usd"],
    }


def changes(config, overrides):
    return tuple(
        replace(section, **{key: value for key, value in overrides.items() if hasattr(section, key)})
        for section in (config.geometry, config.solid, config.losses)
    )


def screening_row(config, name, geometry, solid, losses, inlet_k):
    row = {"case": name, **asdict(geometry)}
    try:
        validate_geometry(geometry)
        row.update(gap_m=geometry.gap_m)
        package = package_estimate(config, geometry, solid)
        row.update(package)
        flow, thermal, warnings = assess(config, geometry, solid, losses, inlet_k)
    except (OperatingPointError, ValueError) as error:
        return row | {"status": "unresolved", "warnings": str(error)}
    nominal, stress = guard(thermal["20"]), guard(thermal["22"])
    in_domain = all("outside" not in warning for warning in warnings)
    basic_pass = (
        in_domain and nominal["guard_pass"] and package["fits_package_allowance"]
        and package["fan_catalog_screen"] and package["nominal_allowance_usd"] < 150
    )
    row.update(
        status="screen-pass" if basic_pass else "screen-fail",
        warnings="; ".join(warnings),
        thermal_domain=in_domain,
        fan_upper_catalog_w=config.fan.upper_catalog_electric_w,
        **flow,
    )
    row.update({f"nominal_{key}": value for key, value in nominal.items()})
    row.update({f"stretch_{key}": value for key, value in stress.items()})
    for power in (10, 20, 22):
        point = thermal[str(power)]
        row[f"rise_{power}w_k"] = point["rise_k"]
        row[f"source_{power}w_k"] = point["source_k"]
    row.update(modified_re=thermal["20"]["modified_re"], apparent_r_k_w=thermal["20"]["apparent_r_k_w"])
    return row


def design_grid(config):
    sweep = config.raw["sweep"]
    overrides = (
        dict(zip(sweep, values, strict=True)) for values in product(*sweep.values())
    )
    rows = [
        screening_row(config, f"M1-grid-{index:02}", *changes(config, item), GUARD_INLET_K)
        for index, item in enumerate(overrides, start=1)
    ]
    feasible = [row for row in rows if row["status"] == "screen-pass"]

    def objectives(row):
        return (
            -row["nominal_limiting_margin_k"], row["exchanger_mass_kg"],
            row["core_drop_pa"], row["machining_depth_to_gap"], row["nominal_allowance_usd"],
        )

    off_design = off_design_overrides(config)["combined-off-design"]
    for row in rows:
        geometry_values = {key: row[key] for key in sweep}
        off_row = screening_row(
            config, row["case"], *changes(config, geometry_values | off_design), GUARD_INLET_K,
        )
        row["combined_off_design_status"] = off_row["status"]
        row["combined_off_design_rise_20w_k"] = off_row.get("rise_20w_k")
        row["combined_off_design_limiting_margin_k"] = off_row.get("nominal_limiting_margin_k")
        row["combined_off_design_warnings"] = off_row["warnings"]
        row["pareto"] = False
        if row["status"] == "screen-pass":
            current = objectives(row)
            row["pareto"] = not any(
                all(a <= b for a, b in zip(objectives(other), current))
                and any(a < b for a, b in zip(objectives(other), current))
                for other in feasible
            )
    return rows


def off_design_overrides(config):
    bounds = config.raw["sensitivity"]
    flow_unfavorable = {name: bounds[name][0] for name in ("fan_pressure_factor", "fan_flow_factor")}
    flow_unfavorable.update({name: bounds[name][1] for name in (
        "tip_gap_m", "side_clearance_m", "channel_local_k", "jet_k",
    )})
    thermal_unfavorable = {name: bounds[name][1] for name in (
        "film_thickness_m", "dry_contact_m2k_w", "case_to_footprint_k_w", "spreading_factor",
    )}
    thermal_unfavorable.update({name: bounds[name][0] for name in (
        "parasitic_w_k", "airside_factor", "conductivity_w_mk",
    )})
    flow_favorable = {name: bounds[name][1] for name in ("fan_pressure_factor", "fan_flow_factor")}
    flow_favorable.update({name: bounds[name][0] for name in (
        "tip_gap_m", "side_clearance_m", "channel_local_k", "jet_k",
    )})
    return {
        "flow-off-design": flow_unfavorable,
        "thermal-off-design": thermal_unfavorable,
        "flow-favorable": flow_favorable,
        "flow-favorable-no-jet-recovery": flow_favorable | {"jet_k": 1.0},
        "combined-off-design": flow_unfavorable | thermal_unfavorable,
    }


def sensitivity(config):
    rows = []
    for parameter, (low, high) in config.raw["sensitivity"].items():
        for level, value in (("low", low), ("high", high)):
            row = screening_row(config, f"{parameter}-{level}", *changes(config, {parameter: value}), GUARD_INLET_K)
            rows.append(row | {"factor": parameter, "level": level, "value": value})
    for name, overrides in off_design_overrides(config).items():
        row = screening_row(config, name, *changes(config, overrides), GUARD_INLET_K)
        rows.append(row | {"factor": "combined", "level": name, "value": json.dumps(overrides, sort_keys=True)})
    row = screening_row(config, "cool-inlet", config.geometry, config.solid, config.losses, 293.15)
    rows.append(row | {"factor": "inlet_k", "level": "low", "value": 293.15})
    return rows


def flow_validation_diagnostic(config, rows, nominal_core_flow):
    by_name = {row["case"]: row for row in rows}
    flows = [
        by_name[name].get("core_flow_m3_s") for name in ("flow-off-design", "flow-favorable-no-jet-recovery")
    ]
    if None in flows:
        return {"status": "unresolved scenario endpoint"}
    low, high = sorted(flows)
    air = config.air_at(GUARD_INLET_K)
    diagnostic = {}
    for power in (10, 20):
        low_flow = thermal_point(config.geometry, air, config.solid, low, GUARD_INLET_K, power)
        high_flow = thermal_point(config.geometry, air, config.solid, high, GUARD_INLET_K, power)
        span = abs(low_flow["rise_k"] - high_flow["rise_k"])
        nominal = thermal_point(
            config.geometry, air, config.solid,
            nominal_core_flow, GUARD_INLET_K, power,
        )
        diagnostic[str(power)] = {
            "flow_scenario_m3_s": [low, high],
            "predicted_rise_k": sorted([low_flow["rise_k"], high_flow["rise_k"]]),
            "span_k": span,
            "best_centered_half_width_plus_2k": span / 2 + 2,
            "minimum_v14_tolerance_k": 4,
            "v14_tolerance_using_nominal_rise_as_proxy_k": max(
                4, 0.20 * nominal["rise_k"],
            ),
        }
    return diagnostic


def fan_comparison(config):
    rows = []
    adverse = off_design_overrides(config)["combined-off-design"]
    for path, source, fan in ((config.fan_path, config.fan_raw, config.fan), *config.alternatives):
        variant = replace(config, fan_path=path, fan_raw=source, fan=fan)
        for label, inputs in (("nominal", {}), ("combined-off-design", adverse)):
            row = screening_row(
                variant, source["part"], *changes(variant, inputs), GUARD_INLET_K,
            )
            rows.append({
                "part": source["part"], "scenario": label, "source_url": source["source_url"],
                "catalog_typical_w": fan.typical_electric_w,
                "catalog_max_w": fan.upper_catalog_electric_w,
                "total_flow_m3_s": row.get("total_flow_m3_s"),
                "core_flow_m3_s": row.get("core_flow_m3_s"),
                "core_drop_pa": row.get("core_drop_pa"),
                "fan_air_power_w": row.get("fan_air_power_w"),
                "rise_20w_k": row.get("rise_20w_k"),
                "nominal_limiting_margin_k": row.get("nominal_limiting_margin_k"),
                "status": row["status"], "warnings": row["warnings"],
            })
    return rows


def run_study(config):
    inlet = config.raw["inlet_k"]
    flow, thermal, warnings = assess(config, config.geometry, config.solid, config.losses, inlet)
    air = config.air_at(inlet)
    series = {}
    for modes in (20, 40, 80, 160):
        series[str(modes)] = spreading_resistance(
            config.geometry, config.solid.conductivity_w_mk, 1 / thermal["20"]["core_r_k_w"], modes,
        )
    rows = design_grid(config)
    scenarios = sensitivity(config)
    paper_rows, paper_rms = literature_comparison()
    design_airflow = flow["core_flow_m3_s"]
    if inlet != GUARD_INLET_K:
        design_airflow = operating_point(
            config.geometry, config.air_at(GUARD_INLET_K), config.fan, config.losses,
        )["core_flow_m3_s"]
    reference = {
        "baseline_id": config.raw["design_id"], "evidence": "reduced-order analytical predictions",
        "geometry": asdict(config.geometry), "gap_m": config.geometry.gap_m,
        "air": asdict(air) | {"prandtl": air.prandtl},
        "flow": flow, "thermal": thermal, "warnings": warnings,
        "guard": {power: guard(thermal[power]) for power in ("20", "22")},
        "package": package_estimate(config, config.geometry, config.solid),
        "benchmarks": benchmarks(air),
        "literature_comparison_rms_relative": paper_rms,
        "spreading_convergence_k_w": series,
        "flow_validation_diagnostic": flow_validation_diagnostic(config, scenarios, design_airflow),
        "fan_comparison": fan_comparison(config),
        "counts": {
            "all": len(rows), "within_thermal_domain": sum(row.get("thermal_domain", False) for row in rows),
            "screen_pass": sum(row["status"] == "screen-pass" for row in rows),
            "stress_and_screen_pass": sum(
                row["status"] == "screen-pass" and row["stretch_guard_pass"] for row in rows
            ),
            "combined_off_design_pass": sum(
                row["combined_off_design_status"] == "screen-pass" for row in rows
            ),
            "pareto": sum(row["pareto"] for row in rows),
        },
    }
    return reference, rows, scenarios, paper_rows
