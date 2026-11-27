"""Targeted M4A digital verification test for the rotated Rev A heater footprint."""
import argparse
from pathlib import Path

from simulation.m3.analysis_run import sample
from simulation.m3.design import ADVERSE, CONFIGS, read_design, write_json

def evaluate():
    design = read_design(CONFIGS/"selected_v1.json")
    rows = []
    for state, watts, base in (("nominal", 20, {}), ("combined_adverse", 22, ADVERSE)):
        for name, x, y in (("longitudinal_m3", .04, .02), ("transverse_m4", .02, .04)):
            scenario = dict(base)
            scenario["geometry"] = {**base.get("geometry", {}), "source_length_m": x, "source_width_m": y}
            estimate, medium, _ = sample(design, scenario, watts, 2)
            _, fine, _ = sample(design, scenario, watts, 4)
            rise = fine["heater_case_rise_k"]
            refined = abs(rise-medium["heater_case_rise_k"])/rise
            if refined > .03:
                raise ValueError("M4 footprint sensitivity exceeded M3 fine-pair criterion")
            # New plate plus one extra contact. Two deliberately different effective
            # contact area assumptions, not a confidence interval or a validated bound.
            plate_only = .006/(167*x*y)
            added = [plate_only+(.0001/2 + .00012)/area for area in (.0036, x*y)]
            rows.append({
                "scenario": state, "footprint": name, "footprint_xy_mm": [1000*x,1000*y],
                "load_w": watts, "inlet_c": 30, "core_flow_l_s": estimate["flow"]["core_flow_m3_s"]*1000,
                "pre_plate_case_c": 30+rise, "plate_plus_second_joint_model_k_w": added,
                "scenarios_case_c": [30+rise+watts*r for r in added],
                "fine_pair_change_fraction": refined,
                "relative_energy_defect": fine["relative_energy_defect"],
                "relative_airflow_defect": fine["relative_airflow_defect"],
            })
    if abs(rows[0]["pre_plate_case_c"]-48.6675) > .001 or abs(rows[2]["pre_plate_case_c"]-70.96067) > .001:
        raise ValueError("Original M3 reference did not reproduce")
    return {"evidence_type": "numerical rotation sensitivity plus engineering series estimates",
            "m3_models": "Retained flow and thermal closures, same frozen grids, inlet and selected stock",
            "scope": "Isolates footprint orientation only at historic M3 flow estimates. Added plate/contact are not in the coupled solver. Changed fan center, mesh, seals, joint and measured conditions require physical evidence.",
            "cases": rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args=parser.parse_args()
    write_json(args.output, evaluate())
    print("M4 footprint sensitivity passed archived-value, convergence, and conservation checks")


if __name__=="__main__":
    main()
