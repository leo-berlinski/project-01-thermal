"""Millimeter CAD master for shrouded stock heatsink cooling modules."""
from copy import copy
from dataclasses import dataclass
from io import BytesIO
from itertools import combinations
from math import floor

from build123d import (Align, Box, Circle, Color, Compound, Cylinder, Plane,
                       Pos, Rectangle, Rot, Unit, export_step, import_step, loft)
import numpy as np

from .design import write_json


MIN = (Align.MIN, Align.MIN, Align.MIN)
COLORS = {
    "sink": "#b2bdcc", "fan": "#36516d", "transition": "#246982", "seal": "#b27343",
    "shroud": "#538faa", "guard": "#879bb0", "heater": "#c68226",
    "protection": "#b95241", "hardware": "#697382",
}


@dataclass
class Part:
    shape: object
    group: str
    description: str


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def axial_hole(x, y, z, length, radius):
    return Pos(x, y, z) * Rot(0, 90, 0) * Cylinder(
        radius, length, align=(Align.CENTER, Align.CENTER, Align.MIN))


def vertical_hole(x, y, z, length, radius):
    return Pos(x, y, z) * Cylinder(radius, length, align=(Align.CENTER, Align.CENTER, Align.MIN))


def section(x, width, bottom, top, *, circle=False):
    plane = Plane(origin=(x, 0, (bottom + top) / 2), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return plane * (Circle(width / 2) if circle else Rectangle(width, top - bottom))


def grille(x0, x1, width, lower, upper, opening_width, opening_bottom, opening_top, holes=()):
    """Captured 1 mm grille, with 4 mm square holes on 4.6 mm pitch."""
    plate = box(x0, x1, -width / 2, width / 2, lower, upper)
    pitch = 4.6
    ny, nz = floor((opening_width + .6) / pitch), floor((opening_top - opening_bottom + .6) / pitch)
    cutouts = []
    for y in (np.arange(ny) - (ny - 1) / 2) * pitch:
        for z in (np.arange(nz) - (nz - 1) / 2) * pitch + (opening_bottom + opening_top) / 2:
            if all(abs(y - hy) > 4.3 or abs(z - hz) > 4.3 for hy, hz in holes):
                cutouts.append(box(x0 - .2, x1 + .2, y - 2, y + 2, z - 2, z + 2))
    cutouts.extend(axial_hole(x0 - .2, y, z, x1 - x0 + .4, 2.25) for y, z in holes)
    return plate.cut(*cutouts), ny * nz * 16


def build(design):
    p = design.profile
    g = design.geometry
    length, plenum = design.length_mm, design.plenum_mm
    width, base, fin_h = p["width_mm"], p["base_mm"], p["height_mm"]
    edge, core = p["edge_mm"], g.width_m * 1000
    end = base + fin_h + design.tip_gap_mm
    fin_t = p["fin_mm"]
    parts = {}

    def put(name, shape, group, description):
        shape.label = name
        shape.color = Color(COLORS[group])
        parts[name] = Part(shape, group, description)

    sink = box(0, length, -width / 2, width / 2, 0, base)
    pitch = (g.gap_m + g.fin_thickness_m) * 1000
    fins = [box(0, length, i * pitch - core / 2, i * pitch - core / 2 + fin_t, base, base + fin_h)
            for i in range(g.fin_count)]
    sink = sink.fuse(*fins)
    axial = p["air_mover"] == "axial"
    if axial:
        for x in (3.5, length - 3.5):
            for y in (-26.5, 26.5):
                sink -= vertical_hole(x, y, -.1, base + .2, 1.55)
    put("heatsink", sink, "sink", p["sink"] + ", straight-fin nominal envelope proxy")

    for tag, lo, hi in (("L", -width / 2, -core / 2), ("R", core / 2, width / 2)):
        put(f"edge_seal_{tag}", box(0, length, lo, hi, base, end), "seal",
            f"{edge:.2f} mm nominal side filler. Compliant seam effective leakage modeled separately.")
    shroud = box(0, length, -width / 2 - 1.5, width / 2 + 1.5, base, end + 1.5)
    shroud -= box(-1, length + 1, -width / 2, width / 2, base - 1, end)
    put("core_shroud", shroud, "shroud", "Removable U-section, separate from the gasket rails")
    rear, rear_open_area = grille(length + 2.5, length + 3.5, width + 3,
                                  base - 1.5, end + 1.5, core, base, end)
    exhaust_frame = (box(length, length + 4, -width / 2 - 1.5, width / 2 + 1.5, base - 1.5, end + 1.5)
                     - box(length - .1, length + 4.1, -core / 2, core / 2, base, end))
    exhaust_frame -= box(length + 2.5, length + 3.5, -width / 2 - 2, width / 2 + 2, base - 2, end + 2)
    put("exhaust_guard", rear, "guard", f"1 mm grille, 4 mm squares, {rear_open_area} mm2 opening")
    put("exhaust_frame", exhaust_frame, "guard", "Captured exhaust grille rim with 2.5 mm setback")

    fan_right = -plenum
    fan_left = fan_right - p["fan_length_mm"]
    if axial:
        holes = [(y, z) for y in (-25., 25.) for z in (-16., 34.)]
        # Manufacturer frame, mounting axes and conservative bore proxy. Rotor and motor stay as a keep-out.
        fan = box(fan_left, fan_right, -30., 30., -21., 39.)
        fan -= axial_hole(fan_left - 1, 0, 9, p["fan_length_mm"] + 2, 28.)
        for y, z in holes:
            fan -= axial_hole(fan_left - 1, y, z, p["fan_length_mm"] + 2, 2.25)
        put("fan_hub", axial_hole(fan_left + 4., 0, 9., p["fan_length_mm"] - 8., 15.),
            "fan", "Rotor hub envelope only. Treat the complete bore as moving-part exclusion.")
        put("air_mover", fan, "fan", "Delta AFB0612SH-AF00 frame and mounting interface proxy")
        intake, _ = grille(fan_left - 3, fan_left - 2, 60, -21, 39, 57, -19.5, 37.5, holes)
        intake_frame = box(fan_left - 2, fan_left, -30, 30, -21, 39)
        intake_frame -= axial_hole(fan_left - 2.1, 0, 9, 2.2, 28.)
        for y, z in holes:
            intake_frame -= axial_hole(fan_left - 2.1, y, z, 2.2, 2.25)
        put("intake_guard", intake, "guard", "Captured 1 mm grille, 4 mm apertures; probe-reach check at M4")
        put("intake_guard_frame", intake_frame, "guard", "2 mm clearance between guard and inlet frame")
        shell = loft([section(-plenum, 60, -21, 39),
                      section(0, width + 3, base - 1.5, end + 1.5)], ruled=True)
        air = loft([section(-plenum, 56, -19, 37, circle=True),
                    section(0, width, base, end)], ruled=False)
        duct = shell - air
        for i, (y, z) in enumerate(holes, 1):
            duct -= axial_hole(fan_right - .2, y, z, 5.2, 2.25)
            shank = axial_hole(fan_left - 3, y, z, p["fan_length_mm"] + 6., 2.)
            put(f"fan_shank_{i}", shank, "hardware", "M4 shank proxy; clips/heads resolved with guard at M4")
    else:
        y0 = 17.5
        z0 = base + (fin_h + design.tip_gap_mm) / 2
        body_base, body_top = z0 - 7.5, z0 + 7.5
        holes = [(fan_right - 45.4, y0 - 23.), (fan_right - 7.4, y0 + 20.)]
        fan = box(fan_left, fan_right, y0 - 27.3, y0 + 24.0, body_base, body_top)
        fan -= vertical_hole(fan_right - 25.4, y0, body_top - 4, 5, 13.)
        # Simplified exhaust opening. Solid interior is a supplier keep-out.
        fan -= box(fan_right - 3, fan_right + .1, -8.8, 8.8, z0 - 6.1, z0 + 6.1)
        for x, y in holes:
            fan -= vertical_hole(x, y, body_base - 1, 17, 2.25)
        put("air_mover", fan, "fan", "Delta BFB0512HH-F00 rectangular worst-case housing and port proxy")
        cap = box(fan_left, fan_right, y0 - 27.3, y0 + 24, body_top, body_top + 3)
        for x in np.arange(fan_right - 34.4, fan_right - 15, 6):
            for y in np.arange(y0 - 9, y0 + 10, 6):
                cap -= vertical_hole(x, y, body_top - 1, 5, 1.9)
        for x, y in holes:
            cap -= vertical_hole(x, y, body_top - 1, 5, 2.25)
        put("intake_guard", cap, "guard", "Top guard, 3.8 mm apertures over blower intake")
        shell = loft([section(-plenum, 20.6, body_base, body_top),
                      section(0, width + 3, base - 1.5, end + 1.5)], ruled=True)
        air = loft([section(-plenum, 17.6, z0 - 6.1, z0 + 6.1),
                    section(0, width, base, end)], ruled=True)
        duct = shell - air
        bridge = box(fan_left, fan_right, y0 - 27.3, y0 + 24., body_base - 2, body_base)
        for x, y in holes:
            bridge -= vertical_hole(x, y, body_base - 3, 4, 2.25)
        put("blower_bridge", bridge, "hardware", "Drill flat sheet mounting bridge across blower body")
    put("inlet_transition", duct, "transition", "Smooth transition with apertures at fan and shroud faces")

    def heater_location(shape):
        return Pos(length / 2, 0, 0) * (shape if axial else Rot(0, 0, 90) * shape)

    # Heater case proxy omits the winding and uses terminals as electrical keep-outs.
    heater = box(-24.55, 24.55, -14, 14, -2.7, -.1)
    heater = heater.fuse(box(-21.5, 21.5, -7.1, 7.1, -14.9, -2.7))
    for sign in (-1, 1):
        terminal = box(-36.25, -21., -1.7, 1.7, -8., -6.5)
        boot = box(-36.45, -24.6, -2.7, 2.7, -9., -5.5) - terminal
        if sign > 0:
            terminal, boot = (Rot(0, 0, 180) * body for body in (terminal, boot))
        heater = heater.fuse(terminal)
        put("terminal_boot_left" if sign < 0 else "terminal_boot_right", heater_location(boot), "seal",
            "Insulating lug boot envelope, confirm hot rating and wire closure at M4")
    put("heater_case", heater_location(heater), "heater", "Ohmite/ARCOL HS50 mounting and terminal envelope")
    put("thermal_interface", heater_location(box(-20, 20, -10, 10, -.1, 0)), "heater",
        "Grease effective footprint, 40 × 20 mm and nominal 0.10 mm bond line")
    put("overtemp_switch", heater_location(box(-10, 10, 7.1, 26.5 if axial else 20., -14, -3)), "protection",
        "Cantherm CS-7 body/terminal keep-out beside case. Spring saddle and lag require M4.")
    span = width / 2 if axial else length / 2 - 3.5
    for i, center in enumerate((-14., 14.), 1):
        put(f"heater_bridge_{i}", heater_location(box(center - 4, center + 4, -span, span, -17.8, -15.8)),
            "hardware", "Spring clamp strap with separate thermal and electrical stand-off pad")
        put(f"heater_pad_{i}", heater_location(box(center - 4, center + 4, -9, 9, -15.8, -14.9)),
            "seal", "Electrically insulating clamp cushion")
    start = -8. if axial else 0.
    finish = length + 8. if axial else length
    guard_w = width + 3.
    guard = box(start, finish, -guard_w / 2, guard_w / 2, -22., -2.5)
    guard -= box(start + 1.5, finish - 1.5, -width / 2, width / 2, -20.5, -2.)
    if axial:
        guard -= box(start - .1, 0, -guard_w / 2 - .1, guard_w / 2 + .1, -10, -2.4)
        guard -= box(finish - 2, finish + 1, -5., 5., -11., -6.)
        put("wire_grommet", box(finish - 1.5, finish, -5, 5, -11, -6)
            - box(finish - 2, finish + 1, -2, 2, -10.5, -6.5), "seal", "Insulated 4 mm wire passage")
    else:
        guard -= box(length / 2 - 5, length / 2 + 5, width / 2 - 1, guard_w / 2 + 1, -11., -6.)
    put("heater_guard", guard, "guard",
        "Bent aluminum terminal shield with deburred grommet slot; corner closures require M4")
    for tag, lo, hi in (("L", -guard_w / 2, -width / 2 + 2.), ("R", width / 2 - 2., guard_w / 2)):
        ledge = box(0, length, lo, hi, -2.5, 0)
        if not axial:
            # Leave clearance for heater terminal relief and the central heater guard service opening.
            ledge -= box(length / 2 - 6, length / 2 + 6, lo - 1, hi + 1, -3, 1)
        put(f"base_ledge_{tag}", ledge, "hardware", "Edge support rail, mates guard and underside of sink")
    return parts


def properties(shape):
    bounds = shape.bounding_box()
    return dict(bounds_mm=[list(bounds.min), list(bounds.max)], volume_mm3=float(shape.volume),
                solid_count=len(shape.solids()), valid=bool(shape.is_valid),
                closed=all(shell.wrapped.Closed() for shell in shape.shells()))


def verify_same(expected, actual):
    for key in ("solid_count", "valid", "closed"):
        if not expected[key] or expected[key] != actual[key]:
            raise ValueError(f"STEP topology changed: {key}")
    np.testing.assert_allclose(expected["bounds_mm"], actual["bounds_mm"], rtol=0, atol=1e-4)
    np.testing.assert_allclose(expected["volume_mm3"], actual["volume_mm3"], rtol=1e-6)


def export_checked(parts, output):
    step = output / "step"
    step.mkdir(exist_ok=True)
    assembly = Compound(label="Cooling module", children=[copy(p.shape) for p in parts.values()])
    part_records = {}
    interferences = []
    for (name_a, a), (name_b, b) in combinations(parts.items(), 2):
        bounds_a, bounds_b = (np.asarray(properties(part.shape)["bounds_mm"]) for part in (a, b))
        if np.all(np.minimum(bounds_a[1], bounds_b[1]) - np.maximum(bounds_a[0], bounds_b[0]) > 1e-5):
            overlap = a.shape.intersect(b.shape)
            volume = sum(s.volume for s in overlap.solids()) if overlap is not None else 0.
            if volume > .01:
                interferences.append([name_a, name_b, volume])
    for name, shape, description in [
        *((name, part.shape, part.description) for name, part in parts.items()),
        ("assembly", assembly, "Installed configuration. Loose leads and external bench equipment omitted."),
    ]:
        filename = step / f"{name}.step"
        stream = BytesIO()
        try:
            export_step(shape, stream, unit=Unit.MM, timestamp="2026-11-26T00:00:00")
        except RuntimeError as error:
            raise ValueError(f"STEP export failed: {name}") from error
        filename.write_bytes(stream.getvalue())
        original, imported = properties(shape), properties(import_step(filename))
        verify_same(original, imported)
        part_records[name] = original | {"description": description}
    limits = np.array([120, 100, 65])
    lower, upper = part_records["assembly"]["bounds_mm"]
    dimensions = np.array(upper) - lower
    record = dict(parts=part_records, step_unit="mm", envelope_mm=dimensions.tolist(),
                  fit_with_allowance=bool(np.all(dimensions + (1.5, 1., 1.) <= limits)),
                  dimensional_allowance_mm=[1.5, 1., 1.], unintended_interferences=interferences)
    write_json(output / "cad.json", record)
    if interferences:
        raise ValueError(f"positive CAD interferences: {interferences}")
    if not record["fit_with_allowance"]:
        raise ValueError(f"assembly exceeds operating envelope allowance: {dimensions}")
    return record
