"""Generate the case mesh bundle, solve, check and plot under the M3 contract."""
import math

import numpy as np
from scipy.optimize import brentq

from .design import ADVERSE, SCENARIOS, evaluate, write_json
from .figures import field_figure, sensitivity_figure
from .thermal import benchmarks, solve


def sample(design, scenario, heater_w, refinement):
    g, air, solid, estimate = evaluate(design, scenario)
    args = dict(fin_edge_margin_m=design.profile["edge_mm"] / 1000, method=estimate["thermal_closure"],
                bank_imbalance=scenario.get("bank_imbalance", 0),
                center_depletion=scenario.get("center_depletion", 0))
    flow = estimate["flow"]
    if abs(flow["pressure_residual_pa"]) > .01 or flow["branch_pressure_residual_pa"] > .01:
        raise ValueError("Installed pressure network failed closure")
    metric, fields = solve(g, air, solid, flow["core_flow_m3_s"], heater_w, refinement, **args)
    if (metric["linear_relative_residual"] > 1e-8 or metric["relative_energy_defect"] > .02
            or metric["relative_airflow_defect"] > .01 or metric["minimum_cell_volume_m3"] <= 0):
        raise ValueError("Numerical balance or control volume check failed")
    return estimate, metric, fields


def convergence(metrics):
    a, b, c = [row["heater_case_rise_k"] for row in metrics]
    fine_change = abs(b - c) / abs(c)
    if fine_change > .03:
        raise ValueError("M3 case rise exceeds the 3% fine-pair limit")
    ratio = (a - b) / (b - c) if b != c else 0
    order = math.log2(ratio) if ratio > 1 else None
    gci = 1.25 * fine_change / (2**order - 1) if order else None
    return dict(fine_pair_relative_change=fine_change, observed_order=order, fine_gci_fraction=gci)


def cases(design, output):
    bench = benchmarks()
    levels = []
    for refinement in (1, 2, 4):
        estimate, metrics, fields = sample(design, {}, 20, refinement)
        levels.append(metrics)
        grid = {name: fields[name] for name in ("x_m", "y_m", "z_m")}
        grid["solid_mask"] = np.isfinite(fields["solid_rise_k"])
        grid["channel_count"] = fields["channel_rise_k"].shape[0]
        np.savez_compressed(output / f"mesh_{refinement}.npz", **grid)
        np.savez_compressed(output / f"fields_{refinement}.npz", **fields)
    field_figure(levels, fields, output)
    fine = levels[-1]
    nominal_rise = fine["heater_case_rise_k"]
    scenarios = {}
    for label, scenario in (("nominal", {}), *SCENARIOS.items(), ("combined adverse", ADVERSE)):
        if label == "slot tolerance":
            tol = .10 if design.family == "skived-axial" else .20
            scenario = {"geometry": {"fin_thickness_m": design.geometry.fin_thickness_m + tol / 1000}}
        flow, metric, _ = sample(design, scenario, 22, 2)
        scenarios[label] = {"case_22_c": 30 + metric["heater_case_rise_k"],
                            "analytical_case_22_c": flow["thermal"]["22"]["source_k"] - 273.15,
                            "core_l_s": 1000 * flow["flow"]["core_flow_m3_s"],
                            "bypass_fraction": flow["flow"]["bypass_flow_m3_s"] / flow["flow"]["total_flow_m3_s"],
                            "inputs": scenario}
    flow, adverse_fine, _ = sample(design, ADVERSE, 22, 4)
    scenarios["combined adverse"]["fine_case_22_c"] = 30 + adverse_fine["heater_case_rise_k"]
    sensitivity_figure(scenarios, output)

    flow_floor_l_s = None
    if design.family == "skived-axial":
        g, air, solid, adverse = evaluate(design, ADVERSE)
        def rise_remaining(q):
            point, _ = solve(g, air, solid, q, 22, 2, bank_imbalance=ADVERSE["bank_imbalance"],
                             center_depletion=ADVERSE["center_depletion"],
                             fin_edge_margin_m=design.profile["edge_mm"] / 1000)
            return point["heater_case_rise_k"] - 40
        flow_floor_l_s = 1000 * brentq(rise_remaining, .001, .007, xtol=1e-8)

    write_json(output / "case_results.json", {
        "analysis": estimate, "benchmarks": bench, "levels": levels, "convergence": convergence(levels),
        "stress_scenarios": scenarios, "combined_adverse_minimum_core_l_s_for_70_c": flow_floor_l_s,
        "numerical_case_c": {str(w): 30 + w * nominal_rise / 20 for w in (10, 20, 22)},
        "numerical_apparent_k_w": nominal_rise / 20,
        "numerical_20_w_pass": 30 + nominal_rise <= 70 and nominal_rise / 20 <= 2,
        "numerical_22_w_stress_pass": 30 + 1.1 * nominal_rise <= 70,
    })
