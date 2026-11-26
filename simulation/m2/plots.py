"""Reproducible scientific graphics and compact level-by-level export."""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np


DARK, TEAL, GOLD = "#17354a", "#087c83", "#b95f2d"


def save(fig, path):
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def cad_view(cad, output):
    fig = plt.figure(figsize=(7.9, 3.45), layout="constrained")
    ax = fig.add_subplot(projection="3d", proj_type="ortho")
    for name, color in (("solid", TEAL), ("cover", "#708da6")):
        lo, hi = cad["bodies"][name]["bounds_mm"]
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        vertices = np.array([(x0, z0, y0), (x1, z0, y0), (x1, z1, y0), (x0, z1, y0),
                             (x0, z0, y1), (x1, z0, y1), (x1, z1, y1), (x0, z1, y1)])
        faces = ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
        ax.add_collection3d(Poly3DCollection([vertices[list(face)] for face in faces],
                                             facecolor=color, edgecolor=DARK, alpha=.87, linewidth=.65))
        midpoint = vertices.mean(axis=0)
        ax.text(midpoint[0], -3, midpoint[2], name.capitalize(), color=DARK)
    length, span = cad["bodies"]["solid"]["bounds_mm"][1][::2]
    ymin = cad["bodies"]["solid"]["bounds_mm"][0][1]
    ymax = cad["bodies"]["cover"]["bounds_mm"][1][1]
    ax.set(xlim=(0, length), ylim=(0, span), zlim=(ymin, ymax), xlabel="Length (mm)",
           ylabel="Span (mm)", zlabel="Height (mm)")
    ax.set_box_aspect((length, span, ymax - ymin), zoom=1.12)
    ax.view_init(elev=22, azim=-62)
    save(fig, output / "cad.png")


def write(case, output):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": DARK, "text.color": DARK, "axes.grid": False})
    summary = json.loads((output / "benchmarks.json").read_text())
    rows = summary["levels"]
    cad_view(json.loads((output / "cad.json").read_text()), output)
    with np.load(output / "fields_1.npz") as coarse, np.load(output / "fields_4.npz") as fine:
        x, y = 1e3 * coarse["x_edges_m"], 1e3 * coarse["y_edges_m"]
        fig, ax = plt.subplots(figsize=(8, 2.3), layout="constrained")
        ax.set(xlabel="Streamwise x (mm)", ylabel="Normal y (mm)", xlim=(x[0], x[-1]),
               ylim=(y[0], y[-1]), title=f"Coarse imported mesh  •  {rows[0]['mesh']['cells']:,} hexahedra")
        ax.axhspan(y[0], 0, color="#c5dedb")
        ax.axhspan(0, y[-1], color="#eaf1fa")
        ax.add_collection(LineCollection([[(a, y[0]), (a, y[-1])] for a in x] +
                                         [[(x[0], b), (x[-1], b)] for b in y],
                                         colors="#8ba1aa", linewidths=.45))
        ax.axhline(0, color=TEAL, lw=1.7, label="Conformal solid–fluid interface")
        ax.legend(loc="upper right", framealpha=.92)
        save(fig, output / "mesh.png")

        x, y = 1e3 * fine["x_edges_m"], 1e3 * fine["y_edges_m"]
        field = fine["cht_rise_k"]
        xs, ys = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
        fig, (ax, profile) = plt.subplots(2, 1, figsize=(8, 5), layout="constrained",
                                          gridspec_kw={"height_ratios": [2, 1]})
        contour = ax.contourf(xs, ys, field, levels=16, cmap="viridis")
        fig.colorbar(contour, ax=ax, label="Temperature rise (K)", pad=.02)
        ax.axhline(0, ls="--", color="white", lw=1)
        ax.set(xlabel="Streamwise x (mm)", ylabel="Normal y (mm)", title="Fine CHT temperature field")
        profile.plot(xs, fine["source_rise_k"], color=GOLD, label="Heated base surface")
        profile.plot(xs, fine["interface_rise_k"], color=TEAL, ls="--", label="Interface")
        profile.set(xlabel="Streamwise x (mm)", ylabel="Rise (K)")
        profile.grid(alpha=.25)
        profile.legend(frameon=False, loc="best")
        save(fig, output / "thermal.png")

        field = fine["slab_rise_k"]
        ns = field.shape[0]
        yf = ys[ns:] / y[-1]
        bc = case.boundary
        delta = bc.slab_hot_temperature - bc.inlet_temperature
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.1), layout="constrained")
        axes[0].plot([delta, 0], [y[0], 0], color=DARK, label="Analytical")
        axes[0].scatter(field[:, field.shape[1] // 2], ys[:ns], s=12, facecolors="white",
                        edgecolors=TEAL, label="Fine FV centers")
        axes[0].set(xlabel="Rise above cold face (K)", ylabel="Normal y (mm)", title="Solid conduction")
        eta = np.linspace(0, 1, 200)
        axes[1].plot(6 * eta * (1 - eta), eta, color=DARK, label="Analytical")
        axes[1].scatter(fine["axial_velocity_m_s"] / bc.bulk_velocity, yf, s=12,
                        facecolors="white", edgecolors=TEAL, label="Fine FV centers")
        axes[1].set(xlabel="Axial velocity / bulk velocity", ylabel="Normal y / full gap",
                    title="Fully developed flow")
        for ax in axes:
            ax.grid(alpha=.25)
            ax.legend(frameon=False, fontsize=8)
        save(fig, output / "profiles.png")

    fig, axes = plt.subplots(1, 2, figsize=(8, 2.9), layout="constrained")
    steps = np.array([row["mesh"]["x_width_m"] * 1000 for row in rows])
    for ax, field, label in zip(axes, ("source_area_mean_rise_k", "pressure_drop_pa"),
                                ("Mean heated-surface rise (K)", "Pressure loss (mPa)")):
        multiplier = 1000 if field == "pressure_drop_pa" else 1
        values = np.array([row["cht"][field] * multiplier for row in rows])
        ax.plot(steps, values, "o-", lw=1.5, color=TEAL)
        ax.set(xlabel="Streamwise cell size (mm)", ylabel=label)
        ax.ticklabel_format(axis="y", useOffset=False)
        ax.grid(alpha=.25)
    save(fig, output / "convergence.png")

    with (output / "levels.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("multiplier", "cells", "slab_heat_w", "pressure_drop_pa",
                         "source_rise_k", "outlet_bulk_rise_k", "energy_relative_error"))
        for row in rows:
            writer.writerow((row["multiplier"], row["mesh"]["cells"], row["slab"]["hot_heat_w"],
                             row["flow"]["pressure_drop_pa"], row["cht"]["source_area_mean_rise_k"],
                             row["cht"]["outlet_bulk_rise_k"], row["cht"]["energy_relative_error"]))
