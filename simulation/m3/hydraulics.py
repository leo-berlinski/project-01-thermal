"""Installed pressure estimates with Fanning reference-length normalization."""
from math import hypot, sqrt

import numpy as np
from scipy.optimize import brentq

from analysis.model import OperatingPointError, flow_network


def terms(passage, flow, air):
    developed, _, local = passage.pressure_terms(flow, air)
    speed = flow / passage.area_m2
    # Muzychka–Yovanovich apparent Fanning friction is defined using mean
    # shear. Convert its entrance asymptote to pressure with hydraulic diameter.
    entrance = 6.88 * sqrt(air.viscosity_pa_s * air.density_kg_m3 * passage.length_m * speed**3) / passage.dh_m
    return developed, hypot(developed, entrance), local


def installed(geometry, air, fan, losses):
    core, bypass, face_area = flow_network(geometry, losses)
    branches = [core, *bypass]
    q_limit = fan.flow_m3_s[-1] * losses.fan_flow_factor
    if losses.jet_k < 1:
        raise ValueError("M3 installed model requires nonnegative equivalent jet loss")

    def drop(passage, q):
        _, friction, local = terms(passage, q, air)
        return friction + local

    def branch_flows(pressure):
        if not pressure:
            return [0.] * len(branches)
        flows = []
        for branch in branches:
            upper = q_limit
            while drop(branch, upper) < pressure:
                upper *= 2
            flows.append(brentq(lambda q: drop(branch, q) - pressure, 0, upper, xtol=1e-15))
        return flows

    def pressure_terms(pressure):
        flows = branch_flows(pressure)
        total = sum(flows)
        fan_static = float(np.interp(total / losses.fan_flow_factor, fan.flow_m3_s, fan.static_pa))
        fan_static *= losses.fan_pressure_factor * air.density_kg_m3 / fan.reference_density_kg_m3
        jet = air.density_kg_m3 / 2 * (total / fan.outlet_area_m2)**2
        face = losses.common_k * air.density_kg_m3 / 2 * (total / face_area)**2
        return flows, fan_static, jet, face

    def margin(pressure):
        _, fan_static, jet, face = pressure_terms(pressure)
        return fan_static - pressure - (losses.jet_k - 1) * jet - face

    upper = brentq(lambda p: sum(branch_flows(p)) - q_limit, 0,
                   drop(core, q_limit), xtol=1e-10)
    if margin(upper) >= 0:
        raise OperatingPointError("fan curve ends before installed pressure balance")
    pressure = brentq(margin, 0, upper, xtol=1e-10)
    flows, fan_static, jet, face = pressure_terms(pressure)
    developed, apparent, local = terms(core, flows[0], air)
    return dict(total_flow_m3_s=sum(flows), core_flow_m3_s=flows[0], bypass_flow_m3_s=sum(flows[1:]),
                core_drop_pa=pressure, core_fully_developed_pa=developed,
                core_apparent_friction_pa=apparent, core_local_loss_pa=local,
                common_face_loss_pa=face, fan_static_pa=float(fan_static), jet_dynamic_pa=jet,
                jet_loss_pa=losses.jet_k * jet, fan_total_pa=float(fan_static + jet),
                system_total_pa=pressure + face + losses.jet_k * jet,
                pressure_residual_pa=margin(pressure),
                branch_pressure_residual_pa=max(abs(drop(part, q) - pressure)
                                                for part, q in zip(branches, flows, strict=True)),
                core_re=air.density_kg_m3 * (flows[0] / core.area_m2) * core.dh_m / air.viscosity_pa_s,
                hydraulic_diameter_m=core.dh_m)
