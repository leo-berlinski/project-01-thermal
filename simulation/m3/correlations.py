"""Heat-transfer closures used in the two module architectures."""
from math import expm1, log1p, pi, sqrt

from analysis.model import rectangular_darcy_poiseuille, teertstra_nusselt


def rectangular_uwt_h(gap, height, length, velocity, air, gamma=-.1):
    """Muzychka & Yovanovich (2004) Eqs 45–46, mean uniform-wall model."""
    scale = sqrt(gap * height)
    ratio = min(gap, height) / max(gap, height)
    dh = 2 * gap * height / (gap + height)
    re = air.density_kg_m3 * velocity * scale / air.viscosity_pa_s
    z = length / (scale * re * air.prandtl)
    fanning = rectangular_darcy_poiseuille(ratio) * scale / (4 * dh)
    pr = air.prandtl
    exponent = 2.27 + 1.65 * pr**(1 / 3)
    entry = 2 * .564 / (1 + (1.664 * pr**(1 / 6))**4.5)**(2 / 9) / sqrt(z)
    graetz = 1.5 * .409 * (fanning / z)**(1 / 3)
    developed = 3.24 * fanning / (8 * sqrt(pi) * ratio**gamma)
    return (entry**exponent + (graetz**5 + developed**5)**(exponent / 5))**(1 / exponent) * air.conductivity_w_mk / scale


def film(geometry, air, solid, channel_flow, method):
    """Return bulk-referenced h, isothermal side effectiveness and modified Re."""
    b, h, length = geometry.gap_m, geometry.fin_height_m, geometry.length_m
    speed = channel_flow / (b * h)
    modified_re = air.density_kg_m3 * speed * b**2 / (air.viscosity_pa_s * length)
    capacity = air.density_kg_m3 * air.cp_j_kgk * channel_flow
    area = 2 * h * length
    if method == "rectangular":
        coefficient = rectangular_uwt_h(b, h, length, speed, air) * solid.airside_factor
        return coefficient, -expm1(-coefficient * area / capacity), modified_re
    inlet_h = teertstra_nusselt(modified_re, air.prandtl) * air.conductivity_w_mk / b
    effectiveness = min(.995, inlet_h * solid.airside_factor * area / capacity)
    return -capacity * log1p(-effectiveness) / area, effectiveness, modified_re
