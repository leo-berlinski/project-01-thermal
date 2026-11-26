"""Scientific figures from archived M1 quantities."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np
from scipy.optimize import brentq

from .model import flow_network
from .study import GUARD_INLET_K


def write_figures(output: Path, config, summary, grid, scenarios, literature):
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titleweight": "semibold",
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.alpha": 0.22, "savefig.facecolor": "white", "figure.dpi": 150,
    })

    def save(figure, name):
        figure.savefig(output / f"{name}.png", dpi=185, bbox_inches="tight")
        plt.close(figure)

    air = config.air_at(config.raw["inlet_k"])
    geometry, fan, losses = config.geometry, config.fan, config.losses
    core, bypass, face_area = flow_network(geometry, losses)
    volume = np.linspace(0, fan.flow_m3_s[-1] * losses.fan_flow_factor, 121)
    system = []
    for q in volume:
        def branch_mismatch(core_flow):
            dp = core.pressure_drop(core_flow, air)
            leakage = sum(brentq(
                lambda flow: path.pressure_drop(flow, air) - dp, 0, max(q, 1e-12),
            ) if path.pressure_drop(q, air) >= dp else q for path in bypass)
            return core_flow + leakage - q

        q_core = brentq(branch_mismatch, 0, q) if q else 0
        q_jet = air.density_kg_m3 * (q / fan.outlet_area_m2)**2 / 2
        q_face = air.density_kg_m3 * (q / face_area)**2 / 2
        system.append(core.pressure_drop(q_core, air) + losses.common_k * q_face + (losses.jet_k - 1) * q_jet)
    p = np.interp(volume / losses.fan_flow_factor, fan.flow_m3_s, fan.static_pa)
    p *= air.density_kg_m3 / fan.reference_density_kg_m3 * losses.fan_pressure_factor
    operating = summary["flow"]
    fig, ax = plt.subplots(figsize=(6.3, 3.0), layout="constrained")
    ax.plot(volume * 1000, p, label="Manufacturer static curve (density-scaled)", color="#1c5575")
    ax.plot(volume * 1000, system, label="Modelled equivalent static demand", color="#a4482a")
    ax.scatter(operating["total_flow_m3_s"] * 1000, operating["fan_static_pa"], color="#173643", zorder=4)
    ax.set(xlabel="Total volume flow (L/s)", ylabel="Static-basis pressure (Pa)", ylim=(0, None))
    ax.legend(frameon=False)
    save(fig, "fan_operating_point")

    fig, ax = plt.subplots(figsize=(6.3, 3.6), layout="constrained")
    for usable, label, color, marker in (
        (True, "Within correlation screening domain", "#1c5575", "o"),
        (False, "Outside screening domain", "#a4482a", "x"),
    ):
        rows = [row for row in grid if row.get("thermal_domain") is usable]
        ax.scatter([row["exchanger_mass_kg"] * 1000 for row in rows],
                   [row["nominal_limiting_margin_k"] for row in rows],
                   c=color, marker=marker, label=label)
    ax.scatter(summary["package"]["exchanger_mass_kg"] * 1000,
               summary["guard"]["20"]["limiting_margin_k"], marker="*", s=160,
               color="#d2a12c", edgecolors="#38280d", label="Reference")
    ax.set(xlabel="Exchanger mass (g)", ylabel="Nominal guarded thermal margin (K)")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "design_trade_space")

    nominal = summary["thermal"]["20"]["rise_k"]
    groups = {}
    for row in scenarios:
        if row["factor"] != "combined" and "rise_20w_k" in row:
            groups.setdefault(row["factor"], []).append(row["rise_20w_k"] - nominal)
    groups = sorted(groups.items(), key=lambda pair: max(abs(x) for x in pair[1]))[-10:]
    fig, ax = plt.subplots(figsize=(6.3, 4.1), layout="constrained")
    for i, (name, bounds) in enumerate(groups):
        low, high = min(0, *bounds), max(0, *bounds)
        ax.barh(i, low, color="#1c5575")
        ax.barh(i, high, color="#a4482a")
    translations = {
        "dry_contact_m2k_w": "Combined dry contact", "case_to_footprint_k_w": "Case-to-footprint",
        "airside_factor": "Air-side coefficient", "film_thickness_m": "Interface thickness",
        "fan_flow_factor": "Fan curve flow scale", "tip_gap_m": "Tip clearance",
        "conductivity_w_mk": "Solid conductivity", "spreading_factor": "Spreading multiplier",
        "side_clearance_m": "Side clearance", "parasitic_w_k": "Parasitic conductance",
        "channel_local_k": "Core local loss", "jet_k": "Jet mixing loss (upper case only)",
        "fan_pressure_factor": "Fan curve pressure scale", "inlet_k": "Inlet temperature",
    }
    ax.set_yticks(range(len(groups)), [translations[name] for name, _ in groups])
    ax.axvline(0, color="#173643", linewidth=0.8)
    ax.set(xlabel="Change in 20 W source rise (K)")
    save(fig, "reference_sensitivity")

    fig, ax = plt.subplots(figsize=(6.3, 3.0), layout="constrained")
    re = [row["modified_re"] for row in literature]
    ax.plot(re, [row["modeled_nu_incl_fins"] for row in literature], color="#1c5575", label="Recomputed correlation")
    ax.scatter(re, [row["published_nu_digitized"] for row in literature], marker="s",
               facecolors="white", edgecolors="#a4482a", label="Published experiment, digitized", zorder=3)
    ax.set(xlabel="Modified Reynolds number (gap and length)", ylabel="Gap Nusselt number (inlet basis)")
    ax.legend(frameon=False)
    save(fig, "published_heat_transfer_check")
