"""Engineering figures and preliminary drawing sheets."""
from math import ceil

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from simulation.m2.cad import dimension, orthographic, view
from .cad import COLORS


INK = "#18364a"
ACCENT = "#008086"
GRID = "#dce6eb"
PLOT_STYLE = {"font.size": 10, "axes.labelcolor": INK, "axes.titlecolor": INK,
              "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False,
              "axes.spines.right": False, "axes.edgecolor": GRID, "figure.facecolor": "white"}


def plot_assemblies(parts, output):
    geometries = []
    for name, part in parts.items():
        vertices, triangles = part.shape.tessellate(.18, .16)
        xyz = np.asarray([list(vertex) for vertex in vertices])
        triangles = xyz[np.asarray(triangles)]
        normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        shading = np.abs(normal @ np.asarray([-.3, -.4, .866]) /
                         np.maximum(np.linalg.norm(normal, axis=1), 1e-9))
        color = (.54 + .45 * shading[:, None]) * np.asarray(to_rgb(COLORS[part.group]))
        geometries.append((name, part.group, triangles, color))
    for exploded in (False, True):
        fig = plt.figure(figsize=(10.5, 6.0), layout=None)
        ax = fig.add_axes((.02, .04, .96, .84), projection="3d")
        cloud = []
        for name, group, triangles, color in geometries:
            shift = np.zeros(3)
            if exploded:
                if name.startswith("intake_guard"):
                    shift[0] = -31
                elif "blower_bridge" in name or group == "fan" or name.startswith("fan_shank"):
                    shift[0] = -19
                elif group == "transition":
                    shift[0] = -8
                elif name.startswith("exhaust_"):
                    shift[0] = 15
                elif group == "shroud":
                    shift[2] = 30
                elif name.startswith("edge_seal"):
                    shift[1] = -11 if name.endswith("L") else 11
                elif name == "heater_guard" or name == "wire_grommet":
                    shift[2] = -37
                elif name.startswith("base_ledge"):
                    shift[2] = -9
                elif name == "overtemp_switch":
                    shift[2] = -19
                elif name.startswith("heater_") or name == "thermal_interface":
                    shift[2] = -16 if name == "heater_case" else -21
            moved = triangles + shift
            cloud.append(moved.reshape(-1, 3))
            ax.add_collection3d(Poly3DCollection(moved, facecolors=color, edgecolors="none"))
        bounds = np.concatenate(cloud)
        lo, hi = bounds.min(axis=0) - 2, bounds.max(axis=0) + 2
        ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2]))
        ax.set_box_aspect(hi - lo, zoom=1.02)
        ax.view_init(elev=25 if not exploded else 29, azim=-61 if not exploded else -52)
        ax.set_axis_off()
        fig.text(.053, .92, "Exploded assembly" if exploded else "Installed cooling module",
                 color=INK, fontsize=21, weight="bold")
        fig.text(.054, .873, "Flow travels from the fan through the transition and fin bank.",
                 color=INK, fontsize=10)
        groups = (("fan", "Air mover"), ("transition", "Transition"), ("sink", "Heatsink"),
                  ("shroud", "Shroud"), ("guard", "Guards"), ("heater", "Heater"),
                  ("protection", "Cutoff"))
        fig.legend(handles=[Line2D([], [], marker="s", linestyle="", color=COLORS[group], label=label)
                            for group, label in groups], loc="lower center", ncol=len(groups),
                   frameon=False, bbox_to_anchor=(.5, .04))
        fig.savefig(output / ("exploded.png" if exploded else "isometric.png"), dpi=200)
        plt.close(fig)


def scaled_core_dims(pdf, x, y, width, height):
    """Use actual part sizes on the 2:1 section."""
    pdf.setFillColor(HexColor(ACCENT))
    pdf.setStrokeColor(HexColor(ACCENT))
    pdf.setFont("Helvetica", 8)
    pdf.setLineWidth(.45)
    for px in (x, x + 2 * width):
        pdf.line(px * mm, y * mm, px * mm, (y - 14) * mm)
        pdf.line((px - .8) * mm, (y - 12.8) * mm, (px + .8) * mm, (y - 11.2) * mm)
    pdf.line(x * mm, (y - 12) * mm, (x + 2 * width) * mm, (y - 12) * mm)
    pdf.drawCentredString((x + width) * mm, (y - 11) * mm, f"{width:.2f}")
    for py in (y, y + 2 * height):
        pdf.line((x - 14) * mm, py * mm, x * mm, py * mm)
        pdf.line((x - 12.8) * mm, (py - .8) * mm, (x - 11.2) * mm, (py + .8) * mm)
    pdf.line((x - 12) * mm, y * mm, (x - 12) * mm, (y + 2 * height) * mm)
    pdf.saveState()
    pdf.translate((x - 13) * mm, (y + height) * mm)
    pdf.rotate(90)
    pdf.drawCentredString(0, 0, f"{height:.2f}")
    pdf.restoreState()


def drawings(design, parts, record, output):
    p = design.profile
    pdf = canvas.Canvas(str(output / "module_drawings.pdf"), pagesize=landscape(A3), invariant=True)
    pdf.setTitle(f"{design.design_id} preliminary cooling module drawings")
    sink = parts["heatsink"].shape
    lower, upper = np.array(record["parts"]["assembly"]["bounds_mm"])
    width = p["width_mm"]
    length = design.length_mm
    configurations = (("PLAN", (70, 145), lambda v: (v.X - lower[0], v.Y - lower[1])),
                      ("SIDE", (70, 48), lambda v: (v.X - lower[0], v.Z - lower[2])),
                      ("END", (254, 48), lambda v: (v.Y - lower[1], v.Z - lower[2])))
    shapes = [part.shape for name, part in parts.items() if name not in
              ("intake_guard", "exhaust_guard", "fan_hub", "thermal_interface")]

    def heading(sheet, title):
        pdf.setFillColor(HexColor(INK))
        pdf.setFont("Helvetica-Bold", 24)
        pdf.drawString(20 * mm, 268 * mm, title)
        pdf.setFont("Helvetica", 10)
        pdf.drawString(20 * mm, 259 * mm, "PROJECT 01    /    M3 PRELIMINARY    /    DIMENSIONS IN mm")
        pdf.setStrokeColor(HexColor(GRID))
        pdf.line(20 * mm, 253 * mm, 400 * mm, 253 * mm)
        pdf.line(20 * mm, 32 * mm, 400 * mm, 32 * mm)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(20 * mm, 21 * mm, f"{design.design_id.upper()}    /    REV 1")
        pdf.drawRightString(400 * mm, 21 * mm, f"SHEET {sheet} OF 2    /    PRELIMINARY")

    heading(1, "Cooling module assembly")
    for name, (x, y), project in configurations:
        pdf.setFillColor(HexColor(INK))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(x * mm, (y - 13) * mm, name + "  1:1")
        view(pdf, x, y, 1., orthographic(shapes, project))
    # Use measured assembly bounds in the same projected coordinates.
    lx, ly, lz = np.round(upper - lower, 2)
    dimension(pdf, (70, 145 + ly), (70 + lx, 145 + ly), 11)
    dimension(pdf, (70, 145), (70, 145 + ly), -14)
    dimension(pdf, (254 + ly, 48), (254 + ly, 48 + lz), 10)
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica", 11)
    for index, line in enumerate((
        "Outline projections omit grille lattice and fan hub for clarity.",
        "Flow is left to right in plan and side. X = 0 at the sink inlet.",
        "Z = 0 is the base underside. Heater source patch is centered.",
        ("Axial intake center is 9 mm above underside datum." if p["air_mover"] == "axial"
         else "The centrifugal intake faces up. Maintain free space over the grille."),
        "Install with independent stand clearance beneath the inlet.",
        "Released hardware, fittings and finished tolerances require M4.",
    )):
        pdf.drawString(236 * mm, (220 - index * 8) * mm, line)
    pdf.showPage()

    heading(2, "Core, shroud and mount interfaces")
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(42 * mm, 239 * mm, "CORE SECTION AT INLET   2:1")
    view(pdf, 43, 168, 2., orthographic([sink], lambda v: (v.Y + width / 2, v.Z)))
    scaled_core_dims(pdf, 43, 168, width, p["base_mm"] + p["height_mm"])
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(42 * mm, (54 + width + 5) * mm, "SINK PLAN   1:1")
    view(pdf, 43, 54, 1., orthographic([sink], lambda v: (v.X, v.Y + width / 2)))
    dimension(pdf, (43, 54), (43 + length, 54), -9)
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica", 11)
    details = (
        p["sink"],
        f"Core base {p['base_mm']:.2f}  /  {p['count']} fins at effective {p['fin_mm']:.2f} thickness",
        f"Nominal tip clearance {design.tip_gap_mm:.2f}; target as-built 0.30 to 0.90",
        f"Transition axial length {design.plenum_mm:.1f}; shell wall nominal 1.5",
        "Exhaust 4 mm apertures; first grille face 2.5 beyond fin exit",
        "Under-base terminal cover and two spring straps",
        "Thermal interface nominal 0.10, effective footprint 40 x 20",
        "Commercial heat sink profile and holes are supplier proxies",
        ("Fan mounting pitch 50 x 50; 4 holes nominal dia. 4.5" if p["air_mover"] == "axial" else
         "Blower bridge transfers supplier 2-hole pattern"),
        "Verify supplied geometry and probe access before detailing",
    )
    for index, line in enumerate(details):
        pdf.drawString(232 * mm, (220 - index * 10) * mm, line)
    pdf.showPage()
    pdf.save()


def field_figure(metrics, fields, output):
    x, y, z = (fields[f"{axis}_m"] * 1000 for axis in "xyz")
    solid = fields["solid_rise_k"]
    channel = fields["channel_rise_k"]
    with plt.rc_context(PLOT_STYLE):
        fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.7), constrained_layout=True)
        panels = ((x, y, solid[:, :, 0].T, "Base underside", "Width (mm)", "inferno"),
                  (y, z, np.ma.masked_invalid(solid[solid.shape[0] // 2].T),
                   "Mid-length fin section", "Height (mm)", "inferno"),
                  (x, np.arange(channel.shape[0] + 1), channel, "Channel bulk air", "Channel", "viridis"))
        for axis, (a, b, values, title, label, cmap) in zip(axes, panels, strict=True):
            plot = axis.pcolormesh(a, b, values, cmap=cmap, shading="flat")
            axis.set(title=title, xlabel="Length (mm)" if title != "Mid-length fin section" else "Width (mm)",
                     ylabel=label)
            fig.colorbar(plot, ax=axis, label="Rise above inlet (K)", shrink=.84)
        fig.savefig(output / "thermal_fields.png", dpi=190)
        plt.close(fig)
        fig, ax = plt.subplots(figsize=(6.3, 3.3), constrained_layout=True)
        ax.plot([m["solid_cells"] + m["fluid_cells"] for m in metrics],
                [m["heater_case_rise_k"] for m in metrics], "o-", color=ACCENT)
        ax.set(xscale="log", xlabel="Solid + channel control volumes", ylabel="Heater case rise (K)")
        ax.grid(color=GRID)
        fig.savefig(output / "convergence.png", dpi=180)
        plt.close(fig)


def trade_figure(rows, output):
    with plt.rc_context(PLOT_STYLE):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.), constrained_layout=True)
        for family, color, label in (("extrusion-blower", "#bb7138", "Extrusion and blower"),
                                     ("skived-axial", ACCENT, "Skived sink and axial fan")):
            data = [r for r in rows if r["family"] == family and "case_22_c" in r]
            for axis, x, label_x in zip(axes, ("core_l_s", "envelope_x_mm"),
                                       ("Core airflow (L/s)", "Operating length (mm)"), strict=True):
                axis.scatter([r[x] for r in data], [r["case_22_c"] for r in data], color=color, label=label,
                             marker="o" if family == "skived-axial" else "s", alpha=.8)
                axis.set(xlabel=label_x, ylabel="Predicted case at 22 W (°C)")
                axis.axhline(70, color=INK, linestyle="--", linewidth=1)
                axis.grid(alpha=.25)
        axes[0].legend(frameon=False)
        axes[1].axvline(118.5, color=INK, linestyle=":", linewidth=1)
        fig.savefig(output / "trade_space.png", dpi=190)
        plt.close(fig)


def sensitivity_figure(rows, output):
    with plt.rc_context(PLOT_STYLE):
        fig, ax = plt.subplots(figsize=(8.4, 4.4), constrained_layout=True)
        labels = list(rows)
        mapping = [rows[label]["case_22_c"] for label in labels]
        ax.barh(labels, np.asarray(mapping) - 30, left=30, color=[ACCENT if v < 70 else "#b34f3d" for v in mapping])
        ax.axvline(70, color=INK, linestyle="--", linewidth=1)
        ax.set(xlabel="Numerical case estimate at 22 W (°C)", xlim=(30, ceil(max(72, *mapping) + 3)))
        ax.invert_yaxis()
        fig.savefig(output / "sensitivity.png", dpi=180)
        plt.close(fig)
