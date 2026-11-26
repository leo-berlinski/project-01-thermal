"""Read and validate versioned SI design inputs at the workflow boundary."""

from dataclasses import dataclass, fields
import json
from math import isfinite
from pathlib import Path

from .model import Air, Fan, Geometry, Losses, Solid


@dataclass(frozen=True)
class Config:
    path: Path
    fan_path: Path
    raw: dict
    fan_raw: dict
    geometry: Geometry
    fan: Fan
    losses: Losses
    solid: Solid
    alternatives: tuple[tuple[Path, dict, Fan], ...]

    def air_at(self, inlet_k):
        air = self.raw["air"]
        density = air["pressure_pa"] / (air["gas_constant_j_kgk"] * inlet_k)
        return Air(density, air["viscosity_pa_s"], air["conductivity_w_mk"], air["cp_j_kgk"])


def _number(value, label, *, zero=False):
    if type(value) not in (int, float) or not isfinite(value) or value < 0 or (not zero and value == 0):
        raise ValueError(f"{label} must be finite and {'nonnegative' if zero else 'positive'}")
    return value


def _check_keys(section, names, label):
    if not isinstance(section, dict) or set(section) != set(names):
        raise ValueError(f"{label} requires exactly: {', '.join(sorted(names))}")


def _parameters(kind, section, zero_ok=()):
    names = {field.name for field in fields(kind)}
    _check_keys(section, names, kind.__name__)
    for name, value in section.items():
        _number(value, name, zero=name in zero_ok)
    return kind(**section)


def validate_geometry(geometry):
    if type(geometry.fin_count) is not int or geometry.fin_count < 2:
        raise ValueError("fin_count must be an integer >= 2")
    if geometry.gap_m <= 0:
        raise ValueError("fin_count and thickness leave no positive channel gap")
    if geometry.source_length_m > geometry.length_m or geometry.source_width_m > geometry.width_m:
        raise ValueError("source footprint must fit on the base")


GEOMETRY_ZERO = ("tip_gap_m", "side_clearance_m")
SOLID_ZERO = (
    "film_thickness_m", "dry_contact_m2k_w", "case_to_footprint_k_w",
    "parasitic_w_k", "spreading_factor",
)
LOSS_ZERO = ("channel_local_k", "bypass_local_k", "jet_k", "common_k")
SWEEP_FIELDS = ("width_m", "fin_height_m", "fin_count")
SENSITIVITY_FIELDS = (
    "film_thickness_m", "dry_contact_m2k_w", "case_to_footprint_k_w", "parasitic_w_k",
    "spreading_factor", "airside_factor", "fan_pressure_factor", "fan_flow_factor", "tip_gap_m",
    "side_clearance_m", "channel_local_k", "jet_k", "conductivity_w_mk",
)


def _read_fan(path):
    raw = json.loads(path.read_text())
    _check_keys(raw, {
        "schema_version", "part", "source_url", "curve_provenance", "flow_m3_min",
        "pressure_mm_water", "outlet_area_m2", "reference_density_kg_m3", "voltage_v",
        "typical_electric_w", "upper_catalog_electric_w",
    }, "fan data")
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 1:
        raise ValueError("unsupported fan data schema")
    for item in ("part", "source_url", "curve_provenance"):
        if not isinstance(raw[item], str) or not raw[item].strip():
            raise ValueError(f"fan {item} must be nonempty text")
    flows, pressure = raw["flow_m3_min"], raw["pressure_mm_water"]
    if not isinstance(flows, list) or not isinstance(pressure, list) or len(flows) != len(pressure):
        raise ValueError("fan flow and pressure arrays must have equal lengths")
    if len(flows) < 3:
        raise ValueError("fan curve requires at least three points")
    q = tuple(_number(value, "fan flow", zero=True) / 60 for value in flows)
    p = tuple(_number(value, "fan pressure", zero=True) * 9.80665 for value in pressure)
    if q[0] != 0 or p[-1] != 0 or p[0] <= 0:
        raise ValueError("fan data must span shutoff to free air")
    if any(b <= a for a, b in zip(q, q[1:])) or any(b > a for a, b in zip(p, p[1:])):
        raise ValueError("fan data requires strictly increasing flow and nonincreasing static pressure")
    data = {field.name: _number(raw[field.name], field.name) for field in fields(Fan)[2:]}
    if data["typical_electric_w"] > data["upper_catalog_electric_w"]:
        raise ValueError("typical fan power exceeds catalog upper value")
    return raw, Fan(q, p, **data)


def load_config(path):
    path = Path(path).resolve()
    raw = json.loads(path.read_text())
    _check_keys(raw, {
        "schema_version", "requirements_revision", "design_id", "fan_data", "alternative_fan_data",
        "geometry", "solid",
        "losses", "air", "inlet_k", "heater_loads_w", "package_allowance_m",
        "fixed_allowance_usd", "stock_allowance_usd", "free_shop_usd", "paid_shop_stress_usd",
        "sweep", "sensitivity",
    }, "configuration")
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 1:
        raise ValueError("unsupported configuration schema")
    if raw["requirements_revision"] != "0.2":
        raise ValueError("unsupported requirements revision")
    if not isinstance(raw["design_id"], str) or not raw["design_id"].strip():
        raise ValueError("design_id must be nonempty text")
    if not isinstance(raw["alternative_fan_data"], list):
        raise ValueError("alternative_fan_data must list local fan files")
    fan_names = [raw["fan_data"], *raw["alternative_fan_data"]]
    for name in fan_names:
        if not isinstance(name, str) or not name or Path(name).name != name or name == "..":
            raise ValueError("fan data must name a file beside the configuration")
    if len(set(fan_names)) != len(fan_names):
        raise ValueError("fan filenames must be distinct")
    geometry = _parameters(Geometry, raw["geometry"], GEOMETRY_ZERO)
    validate_geometry(geometry)
    solid = _parameters(Solid, raw["solid"], SOLID_ZERO)
    losses = _parameters(Losses, raw["losses"], LOSS_ZERO)
    _check_keys(raw["air"], (
        "pressure_pa", "gas_constant_j_kgk", "viscosity_pa_s", "conductivity_w_mk", "cp_j_kgk",
    ), "air")
    for name, value in raw["air"].items():
        _number(value, name)
    if not 293.15 <= _number(raw["inlet_k"], "inlet_k") <= 303.15:
        raise ValueError("inlet_k lies outside the 293.15–303.15 K design window")
    if raw["heater_loads_w"] != [10, 20, 22]:
        raise ValueError("M1 screening requires 10 W, 20 W and 22 W loads")
    if not isinstance(raw["package_allowance_m"], list) or len(raw["package_allowance_m"]) != 3:
        raise ValueError("package_allowance_m requires length, width and height allowances")
    for value in raw["package_allowance_m"]:
        _number(value, "package allowance", zero=True)
    for label in ("fixed_allowance_usd", "stock_allowance_usd", "free_shop_usd", "paid_shop_stress_usd"):
        _number(raw[label], label, zero=True)
    if raw["paid_shop_stress_usd"] < raw["free_shop_usd"]:
        raise ValueError("stress shop allowance cannot be smaller than nominal")
    _check_keys(raw["sweep"], SWEEP_FIELDS, "sweep")
    for name, values in raw["sweep"].items():
        if not isinstance(values, list) or not values:
            raise ValueError(f"sweep {name} must be a nonempty array")
        for value in values:
            _number(value, name)
            if name == "fin_count" and (type(value) is not int or value < 2):
                raise ValueError("sweep fin_count values must be integers >= 2")
        if len(set(values)) != len(values):
            raise ValueError(f"sweep {name} contains duplicate values")
    _check_keys(raw["sensitivity"], SENSITIVITY_FIELDS, "sensitivity")
    nominal = raw["solid"] | raw["losses"] | raw["geometry"]
    for name, bounds in raw["sensitivity"].items():
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError(f"sensitivity {name} requires lower and upper values")
        for bound in bounds:
            _number(bound, name, zero=name in SOLID_ZERO + GEOMETRY_ZERO + LOSS_ZERO)
        if not bounds[0] <= nominal[name] <= bounds[1] or bounds[0] == bounds[1]:
            raise ValueError(f"sensitivity bounds for {name} must enclose its nominal value")
    fan_path = path.with_name(raw["fan_data"])
    fan_raw, fan = _read_fan(fan_path)
    alternatives = tuple(
        (path.with_name(name), *_read_fan(path.with_name(name))) for name in fan_names[1:]
    )
    return Config(path, fan_path, raw, fan_raw, geometry, fan, losses, solid, alternatives)
