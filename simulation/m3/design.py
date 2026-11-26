"""Load as-modelled catalog geometry and evaluate the installed trade space."""
import csv
from dataclasses import dataclass, replace
from itertools import product
import json
from math import expm1, floor, isfinite, sqrt
from pathlib import Path

from analysis.config import _read_fan, load_config
from analysis.model import (Geometry, OperatingPointError, fin_efficiency,
                            spreading_resistance, thermal_point)

from .correlations import film
from .hydraulics import installed


ROOT = Path(__file__).resolve().parents[2]
M1 = ROOT / "analysis/configs"
CONFIGS = Path(__file__).with_name("configs")


@dataclass(frozen=True)
class Design:
    design_id: str
    family: str
    length_mm: float
    plenum_mm: float
    tip_gap_mm: float
    side_leak_mm: float

    @property
    def profile(self):
        return catalog()[self.family]

    @property
    def geometry(self):
        p = self.profile
        patch = (.04, .02) if p["air_mover"] == "axial" else (.02, .04)
        return Geometry(self.length_mm / 1000, (p["width_mm"] - 2 * p["edge_mm"]) / 1000,
                        p["height_mm"] / 1000, p["fin_mm"] / 1000, p["count"], p["base_mm"] / 1000,
                        *patch, self.tip_gap_mm / 1000, self.side_leak_mm / 1000)

    @property
    def envelope_mm(self):
        p = self.profile
        # Includes 4 mm rear guard depth, inlet guard or blower mount, and heater shield.
        if p["air_mover"] == "axial":
            maximum_z = max(39., p["base_mm"] + p["height_mm"] + self.tip_gap_mm + 1.5)
            return [p["fan_length_mm"] + self.plenum_mm + self.length_mm + 11., max(64., p["width_mm"] + 3.),
                    maximum_z + 22.]
        maximum_z = p["base_mm"] + p["height_mm"] + self.tip_gap_mm + 5.
        return [p["fan_length_mm"] + self.plenum_mm + self.length_mm + 4., p["width_mm"] + 3.,
                maximum_z + 22.]

    @property
    def fan_path(self):
        name = self.profile["fan"]
        return (M1 if name.startswith("delta_bfb") else CONFIGS) / name


def catalog():
    return json.loads((CONFIGS / "catalog_v1.json").read_text())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def read_design(path):
    raw = json.loads(path.read_text())
    if not isinstance(raw, dict) or set(raw) != {"schema_version", "requirements_revision", *Design.__annotations__}:
        raise ValueError("invalid M3 design schema")
    if raw.pop("schema_version") != 1 or raw.pop("requirements_revision") != "0.3":
        raise ValueError("unsupported M3 design revision")
    return validate(Design(**raw))


def validate(design):
    if design.family not in catalog() or not isinstance(design.design_id, str) or not design.design_id:
        raise ValueError("unknown module family or missing design ID")
    for field, limits in {"length_mm": (44, 65), "plenum_mm": (7, 29), "tip_gap_mm": (.15, 2.5),
                          "side_leak_mm": (0, 2.5)}.items():
        value = getattr(design, field)
        if type(value) not in (int, float) or not isfinite(value) or not limits[0] <= value <= limits[1]:
            raise ValueError(f"{field} outside {limits} mm")
    if design.family == "skived-axial" and design.length_mm != 60:
        raise ValueError("stock skived heatsink has fixed 60 mm cut length")
    return design


def grille_area_mm2(width_mm, height_mm):
    return 16 * floor((width_mm + .6) / 4.6) * floor((height_mm + .6) / 4.6)


def rectangular_thermal(g, air, solid, flow, heater_w):
    """All-wall rectangular coefficient applied to the active two fin sides."""
    h, _, modified = film(g, air, solid, flow / g.channels, "rectangular")
    eta = fin_efficiency(g.fin_height_m * sqrt(2 * h / (solid.conductivity_w_mk * g.fin_thickness_m)))
    capacity = air.density_kg_m3 * air.cp_j_kgk * flow
    side_area = 2 * g.channels * g.fin_height_m * g.length_m
    conductance = -capacity * expm1(-h * eta * side_area / capacity)
    contact_r = (solid.film_thickness_m / solid.film_conductivity_w_mk + solid.dry_contact_m2k_w) / g.source_area_m2
    spread_r = spreading_resistance(g, solid.conductivity_w_mk, conductance)
    base_r = g.base_thickness_m / (solid.conductivity_w_mk * g.length_m * g.width_m)
    resistance = 1 / conductance + spread_r + base_r + contact_r + solid.case_to_footprint_k_w
    return dict(apparent_r_k_w=resistance, source_k=303.15 + heater_w * resistance,
                rise_k=heater_w * resistance, modified_re=modified, contact_r_k_w=contact_r,
                bulk_h_w_m2k=h, core_r_k_w=1 / conductance, spreading_r_k_w=spread_r,
                base_r_k_w=base_r, case_r_k_w=solid.case_to_footprint_k_w)


def evaluate(design, scenario=None):
    scenario = scenario or {}
    baseline = load_config(M1 / "m1_v1.json")
    p = design.profile
    _, fan = _read_fan(design.fan_path)
    g = replace(design.geometry, **scenario.get("geometry", {}))
    # Conservative full jet dynamic head loss, nominal face and entry coefficients.
    plenum_basis = 1.0 + (18. / design.plenum_mm) ** 2 * p["entry_scale"]
    face = (g.width_m * 1000) * (g.fin_height_m * 1000 + design.tip_gap_mm)
    fraction = grille_area_mm2(g.width_m * 1000, g.fin_height_m * 1000 + design.tip_gap_mm) / face
    # Engineering allowance, not a grille correlation. The adverse case replaces total common K with 5.
    screen_k = 1.5 * (1 - fraction) / fraction**2
    loss = replace(baseline.losses, channel_local_k=plenum_basis,
                   jet_k=p["jet_k"], common_k=1.7 + screen_k)
    loss = replace(loss, **scenario.get("losses", {}))
    # Insulating outer guards and heater terminals are omitted as heat-shedding paths.
    solid = replace(baseline.solid, conductivity_w_mk=p["conductivity_w_mk"],
                    case_to_footprint_k_w=.22, parasitic_w_k=0.)
    solid = replace(solid, **scenario.get("solid", {}))
    air = baseline.air_at(303.15)
    flow = installed(g, air, fan, loss)
    core = flow["core_flow_m3_s"]
    method = "plate-fin" if p["air_mover"] == "axial" else "rectangular"
    therm = {str(w): (thermal_point(g, air, solid, core, 303.15, w) if method == "plate-fin"
                      else rectangular_thermal(g, air, solid, core, w)) for w in (10, 20, 22)}
    modified = therm["20"]["modified_re"]
    aspect = g.gap_m / g.fin_height_m
    m1_domain = (.1 <= modified <= 100 and aspect <= .15 and flow["core_re"] <= 2000)
    domain = m1_domain if method == "plate-fin" else flow["core_re"] <= 2000 and .25 <= aspect <= .5
    optimistic_case = None
    if method == "rectangular":
        h = 1.3 * therm["20"]["bulk_h_w_m2k"]
        capacity = air.density_kg_m3 * air.cp_j_kgk * core
        area = g.length_m * g.channels * (2 * g.fin_height_m + g.gap_m)
        resistance = 1 / (-capacity * expm1(-h * area / capacity))
        optimistic_case = 30 + 20 * (resistance + therm["20"]["contact_r_k_w"] + solid.case_to_footprint_k_w)
    return g, air, solid, {
        "flow": flow, "thermal": therm, "correlation_within_m1_screen_domain": bool(m1_domain),
        "within_screen_domain": bool(domain), "thermal_closure": method,
        "optimistic_floor_case_20_c": optimistic_case, "exhaust_grille_open_fraction": fraction,
        "exhaust_grille_loss_k_estimate": screen_k,
        "gap_height_ratio": aspect, "fan_typical_electric_w": fan.typical_electric_w,
        "fan_upper_catalog_electric_w": fan.upper_catalog_electric_w,
        "heater_contact_case_r_k_w": therm["20"]["contact_r_k_w"] + solid.case_to_footprint_k_w,
        "assumed_channel_local_k": loss.channel_local_k,
    }


SCENARIOS = {
    "low installed fan": {"losses": {"fan_pressure_factor": .75, "fan_flow_factor": .82}},
    "lossy transition and guards": {"losses": {"channel_local_k": 4., "common_k": 5., "jet_k": 1.5}},
    "seal misses": {"geometry": {"tip_gap_m": .0025, "side_clearance_m": .002}},
    "thick interface": {"solid": {"film_thickness_m": .00025, "dry_contact_m2k_w": .0003}},
    "case path": {"solid": {"case_to_footprint_k_w": .35}},
    "material and film": {"solid": {"conductivity_w_mk": 120., "airside_factor": .8}},
    "slot tolerance": {"geometry": {}},
    "bank bias": {"bank_imbalance": .65},
    "hub shadow": {"center_depletion": .75},
}
ADVERSE = {
    "geometry": {"tip_gap_m": .0025, "side_clearance_m": .002},
    "losses": {"fan_pressure_factor": .75, "fan_flow_factor": .82,
               "channel_local_k": 4., "common_k": 5., "jet_k": 1.5},
    "solid": {"film_thickness_m": .00025, "dry_contact_m2k_w": .0003,
              "case_to_footprint_k_w": .35, "conductivity_w_mk": 120., "airside_factor": .8},
    "bank_imbalance": .65,
    "center_depletion": .75,
}


def candidates():
    families = {
        "extrusion-blower": product((44, 48, 50), (9, 13, 16), (.3, .9)),
        "skived-axial": product((60,), (18, 22, 25), (.3, .6, .9)),
    }
    for family, triples in families.items():
        for length, plenum, gap in triples:
            yield validate(Design(f"{family}-{length}-{plenum}-{gap:g}", family, length, plenum, gap, .20))


def cost(design):
    p = design.profile
    common = json.loads((CONFIGS / "common_bom_v1.json").read_text())
    return round(p["fan_cost_usd"] + p["sink_cost_usd"] + sum(row["usd"] for row in common), 2)


def screen(output):
    rows = []
    for design in candidates():
        p = design.profile
        dimensions = design.envelope_mm
        result = {"id": design.design_id, "family": design.family, "length_mm": design.length_mm,
                  "plenum_mm": design.plenum_mm, "tip_gap_mm": design.tip_gap_mm,
                  "envelope_x_mm": dimensions[0], "envelope_y_mm": dimensions[1], "envelope_z_mm": dimensions[2],
                  "fit_with_allowance": all(x + a <= limit for x, a, limit in
                                           zip(dimensions, (1.5, 1.0, 1.0), (120, 100, 65), strict=True)),
                  # Short axial transitions can intersect the heater terminal boot.
                  "interface_clearance_screen": design.family != "skived-axial" or design.plenum_mm >= 22,
                  "cost_usd": cost(design)}
        try:
            g, _, _, estimate = evaluate(design)
            adverse = evaluate(design, ADVERSE)[-1]
        except OperatingPointError as error:
            rows.append(result | {"failure": str(error), "nominal_feasible": False})
            continue
        therm = estimate["thermal"]
        flow = estimate["flow"]
        result.update(case_20_c=therm["20"]["source_k"] - 273.15,
                      case_22_c=therm["22"]["source_k"] - 273.15,
                      adverse_22_c=adverse["thermal"]["22"]["source_k"] - 273.15,
                      resistance_20_k_w=therm["20"]["apparent_r_k_w"],
                      core_l_s=flow["core_flow_m3_s"] * 1000, branch_pressure_pa=flow["core_drop_pa"],
                      bypass_fraction=flow["bypass_flow_m3_s"] / flow["total_flow_m3_s"],
                      hydraulic_re=flow["core_re"], thermal_re_star=therm["20"]["modified_re"],
                      mass_sink_fan_g=1000 * (p["density_kg_m3"]
                                             * (g.volume_m3 + 2 * p["edge_mm"] / 1000 * g.length_m *
                                                g.base_thickness_m)) + p["fan_mass_g"],
                      fan_upper_w=estimate["fan_upper_catalog_electric_w"],
                      within_domain=estimate["within_screen_domain"], failure="")
        result["nominal_feasible"] = (result["fit_with_allowance"] and result["interface_clearance_screen"]
                                      and result["within_domain"] and
                                      result["case_20_c"] <= 70 and result["case_22_c"] <= 70 and
                                      result["resistance_20_k_w"] <= 2 and result["fan_upper_w"] <= 5 and
                                      result["cost_usd"] < 150)
        rows.append(result)
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with (output / "trade_space.csv").open("w") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    eligible = [row for row in rows if row["nominal_feasible"]]
    ranking = sorted(eligible, key=lambda row: (row["adverse_22_c"], row["cost_usd"], row["case_20_c"]))
    write_json(output / "ranking.json", {"screened": len(rows), "eligible": len(eligible), "ranking": ranking})
    return rows
