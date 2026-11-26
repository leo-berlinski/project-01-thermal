"""Steady screening model. Public dimensional inputs and outputs use SI."""

from dataclasses import dataclass
from math import hypot, pi, sqrt, tanh

import numpy as np
from scipy.optimize import brentq


@dataclass(frozen=True)
class Geometry:
    """Centred heat source and equal fully shrouded straight fin channels."""

    length_m: float
    width_m: float
    fin_height_m: float
    fin_thickness_m: float
    fin_count: int
    base_thickness_m: float
    source_length_m: float
    source_width_m: float
    tip_gap_m: float
    side_clearance_m: float

    @property
    def gap_m(self):
        return (self.width_m - self.fin_count * self.fin_thickness_m) / self.channels

    @property
    def channels(self):
        return self.fin_count - 1

    @property
    def core_area_m2(self):
        return self.channels * self.gap_m * self.fin_height_m

    @property
    def source_area_m2(self):
        return self.source_length_m * self.source_width_m

    @property
    def volume_m3(self):
        return self.length_m * (
            self.width_m * self.base_thickness_m
            + self.fin_count * self.fin_height_m * self.fin_thickness_m
        )


@dataclass(frozen=True)
class Air:
    """Constant-property dry air with ideal-gas density at the exchanger inlet."""

    density_kg_m3: float
    viscosity_pa_s: float
    conductivity_w_mk: float
    cp_j_kgk: float

    @property
    def prandtl(self):
        return self.cp_j_kgk * self.viscosity_pa_s / self.conductivity_w_mk


@dataclass(frozen=True)
class Fan:
    """Nonincreasing tabulated manufacturer static pressure rise."""

    flow_m3_s: tuple[float, ...]
    static_pa: tuple[float, ...]
    outlet_area_m2: float
    reference_density_kg_m3: float
    voltage_v: float
    typical_electric_w: float
    upper_catalog_electric_w: float


@dataclass(frozen=True)
class Losses:
    """Nonnegative loss coefficients with explicit velocity bases."""

    channel_local_k: float  # Core channel velocity.
    bypass_local_k: float  # Separate on each clearance path using its own velocity.
    jet_k: float  # Blower outlet velocity.
    common_k: float  # Nominal duct face velocity, includes exhaust to room.
    fan_pressure_factor: float  # Installation scenario independent of density correction.
    fan_flow_factor: float


@dataclass(frozen=True)
class Solid:
    """Material and effective interface parameters."""

    conductivity_w_mk: float
    density_kg_m3: float
    film_thickness_m: float
    film_conductivity_w_mk: float
    dry_contact_m2k_w: float
    case_to_footprint_k_w: float
    parasitic_w_k: float
    spreading_factor: float
    airside_factor: float


def slab_resistance(length_m, area_m2, conductivity_w_mk):
    """Uniform one-dimensional conduction resistance, K/W."""
    return length_m / (area_m2 * conductivity_w_mk)


def rectangular_darcy_poiseuille(aspect):
    """Darcy f Re_Dh approximation for fully developed rectangular flow."""
    return 96 * (
        1 + aspect * (-1.3553 + aspect * (
            1.9467 + aspect * (-1.7012 + aspect * (0.9564 - 0.2537 * aspect))
        ))
    )


@dataclass(frozen=True)
class Passage:
    """A straight passage with apparent entrance friction and separate local losses."""

    short_m: float
    long_m: float
    length_m: float
    count: int
    local_k: float

    @property
    def area_m2(self):
        return self.count * self.short_m * self.long_m

    @property
    def dh_m(self):
        return 2 * self.short_m * self.long_m / (self.short_m + self.long_m)

    def pressure_terms(self, flow_m3_s, air):
        """Developed friction, apparent friction incl. development, local loss (Pa)."""
        velocity = flow_m3_s / self.area_m2
        aspect = self.short_m / self.long_m
        po = rectangular_darcy_poiseuille(aspect)
        developed = po * air.viscosity_pa_s * self.length_m * velocity / (2 * self.dh_m**2)
        # Muzychka-Yovanovich n=2, written directly in pressure units.
        entry = 6.88 * sqrt(
            air.viscosity_pa_s * air.density_kg_m3 * self.length_m * velocity**3
            / (self.short_m * self.long_m)
        )
        local = self.local_k * air.density_kg_m3 * velocity**2 / 2
        return developed, hypot(developed, entry), local

    def pressure_drop(self, flow_m3_s, air):
        _, apparent, local = self.pressure_terms(flow_m3_s, air)
        return apparent + local


def teertstra_nusselt(modified_re, prandtl):
    """Inlet-referenced gap Nusselt number from Teertstra et al., Eq. 12."""
    if modified_re == 0:
        return 0.0
    saturated = modified_re * prandtl / 2
    boundary_layer = 0.664 * sqrt(modified_re) * prandtl**(1 / 3) * sqrt(
        1 + 3.65 / sqrt(modified_re)
    )
    return saturated / (1 + (saturated / boundary_layer)**3)**(1 / 3)


def fin_efficiency(argument):
    """One-dimensional straight fin with adiabatic tip, argument mH."""
    return tanh(argument) / argument if argument else 1.0


def core_conductance(geometry, air, core_flow_m3_s, solid):
    """Return core heat conductance in W/K, Nu*, efficiency and a capacity-limit flag."""
    length, height, gap = geometry.length_m, geometry.fin_height_m, geometry.gap_m
    velocity = core_flow_m3_s / geometry.core_area_m2
    modified_re = air.density_kg_m3 * velocity * gap**2 / (air.viscosity_pa_s * length)
    nusselt = teertstra_nusselt(modified_re, air.prandtl)
    capacity = air.density_kg_m3 * core_flow_m3_s * air.cp_j_kgk
    inlet_h = nusselt * air.conductivity_w_mk / gap * solid.airside_factor
    # Teertstra's coefficient includes air heating. Preserve its low-flow capacity
    # limit even when the inlet-based conductance is perturbed in a scenario.
    fin_side_area = 2 * geometry.channels * height * length
    limited = inlet_h * fin_side_area > capacity
    inlet_h = min(inlet_h, capacity / fin_side_area)
    argument = height * sqrt(2 * inlet_h / (solid.conductivity_w_mk * geometry.fin_thickness_m))
    efficiency = fin_efficiency(argument)
    return inlet_h * fin_side_area * efficiency, nusselt, efficiency, modified_re, limited


def spreading_resistance(geometry, conductivity_w_mk, conductance_w_k, modes=80):
    """Centred isoflux patch to smeared uniform Robin cooling, excluding slab mode.

    Each axial index is truncated at modes; symmetry eliminates odd cosine modes.
    """
    length, width = geometry.length_m, geometry.width_m
    if geometry.source_length_m == length and geometry.source_width_m == width:
        return 0.0
    axes = np.arange(modes + 1, dtype=float)
    length_weights = 2 * np.sinc(axes * geometry.source_length_m / length)**2
    width_weights = 2 * np.sinc(axes * geometry.source_width_m / width)**2
    length_weights[0] = width_weights[0] = 1
    waves = np.hypot((2 * pi / length) * axes[:, None], (2 * pi / width) * axes[None, :])
    area = length * width
    h_robin = conductance_w_k / area
    # Suppress the uniform mode, which is already represented by base and core R.
    weight = np.outer(length_weights, width_weights)
    weight[0, 0] = 0
    waves[0, 0] = 1
    k_wave = conductivity_w_mk * waves
    shape = np.tanh(waves * geometry.base_thickness_m)
    impedance = (1 + h_robin / k_wave * shape) / (k_wave * shape + h_robin)
    return float(np.sum(weight * impedance) / area)


class OperatingPointError(ValueError):
    """The installed intersection is outside the provided fan data."""


def flow_network(geometry, losses):
    """Evaluate room-to-room total pressure with parallel core and clearance paths."""
    core = Passage(
        min(geometry.gap_m, geometry.fin_height_m),
        max(geometry.gap_m, geometry.fin_height_m),
        geometry.length_m, geometry.channels, losses.channel_local_k,
    )
    bypass = []
    for gap, span, count in (
        (geometry.tip_gap_m, geometry.width_m, 1),
        (geometry.side_clearance_m, geometry.fin_height_m, 2),
    ):
        if gap > 0:
            bypass.append(Passage(
                min(gap, span), max(gap, span), geometry.length_m, count, losses.bypass_local_k,
            ))
    face_area = (
        (geometry.width_m + 2 * geometry.side_clearance_m)
        * (geometry.fin_height_m + geometry.tip_gap_m)
    )
    return core, bypass, face_area


def operating_point(geometry, air, fan, losses):
    """Solve at common branch pressure. Volumetric flows are at inlet density."""
    core, bypass, face_area = flow_network(geometry, losses)
    max_flow = fan.flow_m3_s[-1] * losses.fan_flow_factor
    # A recovered jet can reduce equivalent static demand. Prove the margin
    # still decreases on every linear fan segment, even without branch slope.
    quadratic = air.density_kg_m3 / 2 * (
        losses.common_k / face_area**2 + (losses.jet_k - 1) / fan.outlet_area_m2**2
    )
    if quadratic < 0:
        flow = np.asarray(fan.flow_m3_s) * losses.fan_flow_factor
        static = np.asarray(fan.static_pa) * (
            losses.fan_pressure_factor * air.density_kg_m3 / fan.reference_density_kg_m3
        )
        slopes = np.diff(static) / np.diff(flow)
        if np.any(slopes > 2 * quadratic * flow[1:]):
            raise OperatingPointError("jet recovery scenario cannot guarantee a unique root")

    def branch_flow(passage, pressure):
        upper_flow = max_flow
        while passage.pressure_drop(upper_flow, air) < pressure:
            upper_flow *= 2
        return brentq(
            lambda flow: passage.pressure_drop(flow, air) - pressure,
            0, upper_flow, xtol=1e-14,
        )

    def network(core_flow):
        developed, apparent, local = core.pressure_terms(core_flow, air)
        core_pressure = apparent + local
        bypass_flows = [branch_flow(path, core_pressure) for path in bypass]
        total_flow = core_flow + sum(bypass_flows)
        jet_dynamic = air.density_kg_m3 * (total_flow / fan.outlet_area_m2)**2 / 2
        face_dynamic = air.density_kg_m3 * (total_flow / face_area)**2 / 2
        return {
            "total_flow_m3_s": total_flow,
            "core_flow_m3_s": core_flow,
            "bypass_flow_m3_s": sum(bypass_flows),
            "core_fully_developed_pa": developed,
            "core_apparent_friction_pa": apparent,
            "core_local_loss_pa": local,
            "core_drop_pa": core_pressure,
            "jet_dynamic_pa": jet_dynamic,
            "jet_loss_pa": losses.jet_k * jet_dynamic,
            "common_face_loss_pa": losses.common_k * face_dynamic,
            "branch_pressure_residual_pa": max(
                (abs(path.pressure_drop(flow, air) - core_pressure)
                 for path, flow in zip(bypass, bypass_flows, strict=True)),
                default=0.0,
            ),
        }

    def pressures(state):
        fan_static = np.interp(
            state["total_flow_m3_s"] / losses.fan_flow_factor, fan.flow_m3_s, fan.static_pa,
        ) * losses.fan_pressure_factor * air.density_kg_m3 / fan.reference_density_kg_m3
        fan_total = fan_static + state["jet_dynamic_pa"]
        system_total = state["core_drop_pa"] + state["common_face_loss_pa"] + state["jet_loss_pa"]
        return fan_static, fan_total, system_total

    def mismatch(core_flow):
        _, fan_total, system_total = pressures(network(core_flow))
        return fan_total - system_total

    max_core = brentq(
        lambda flow: network(flow)["total_flow_m3_s"] - max_flow, 0, max_flow, xtol=1e-14,
    )
    if mismatch(max_core) < 0:
        root = brentq(mismatch, 0, max_core, xtol=1e-15)
    elif abs(mismatch(max_core)) <= 1e-9:
        root = max_core
    else:
        raise OperatingPointError("fan curve ends before installed pressure balance")
    state = network(root)
    fan_static, fan_total, system_total = pressures(state)
    fully_developed = core.pressure_terms(root, air)[0]
    # Match the short- and long-duct asymptotes (Muzychka-Yovanovich Eq. 70).
    entrance_length = geometry.length_m * (
        max(0.0, state["core_apparent_friction_pa"]**2 - fully_developed**2)
        / fully_developed**2
    )
    state.update(
        entrance_length_estimate_m=entrance_length,
        fan_static_pa=float(fan_static),
        fan_total_pa=float(fan_total),
        system_total_pa=float(system_total),
        pressure_residual_pa=float(fan_total - system_total),
        flow_residual_m3_s=state["total_flow_m3_s"] - root - state["bypass_flow_m3_s"],
        fan_air_power_w=float(fan_total * state["total_flow_m3_s"]),
        core_re=air.density_kg_m3 * (root / core.area_m2) * core.dh_m / air.viscosity_pa_s,
        hydraulic_diameter_m=core.dh_m,
    )
    return state


def thermal_point(geometry, air, solid, core_flow_m3_s, inlet_k, heater_w, modes=80):
    """Solve the heater-case resistance network at a supplied through-core flow."""
    core_g, nu, eta, modified_re, limited = core_conductance(
        geometry, air, core_flow_m3_s, solid,
    )
    if core_g <= 0:
        raise ValueError("thermal network requires positive channel heat conductance")
    contact_r = (
        solid.film_thickness_m / solid.film_conductivity_w_mk + solid.dry_contact_m2k_w
    ) / geometry.source_area_m2
    base_r = slab_resistance(
        geometry.base_thickness_m, geometry.length_m * geometry.width_m, solid.conductivity_w_mk,
    )
    spread_r = solid.spreading_factor * spreading_resistance(
        geometry, solid.conductivity_w_mk, core_g, modes,
    )
    main_r = solid.case_to_footprint_k_w + contact_r + base_r + spread_r + 1 / core_g
    apparent_r = 1 / (1 / main_r + solid.parasitic_w_k)
    rise = heater_w * apparent_r
    core_heat = rise / main_r
    parasitic_heat = rise * solid.parasitic_w_k
    capacity = air.density_kg_m3 * core_flow_m3_s * air.cp_j_kgk
    return {
        "heater_w": heater_w, "inlet_k": inlet_k, "source_k": inlet_k + rise, "rise_k": rise,
        "core_outlet_k": inlet_k + core_heat / capacity,
        "mean_fin_base_k": inlet_k + core_heat / core_g,
        "apparent_r_k_w": apparent_r, "main_r_k_w": main_r,
        "contact_r_k_w": contact_r, "base_r_k_w": base_r, "spreading_r_k_w": spread_r,
        "case_r_k_w": solid.case_to_footprint_k_w, "core_r_k_w": 1 / core_g,
        "core_heat_w": core_heat, "parasitic_heat_w": parasitic_heat,
        "heat_residual_w": heater_w - core_heat - parasitic_heat,
        "core_capacity_utilization": core_g / capacity,
        "inlet_nu_ideal": nu, "fin_efficiency": eta, "modified_re": modified_re,
        "capacity_limited": limited,
    }
