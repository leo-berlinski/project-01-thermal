"""Millimeter build123d master. X follows flow, Y is transverse, Z is up."""
from dataclasses import dataclass, field
from itertools import product
from math import atan, degrees, floor

from build123d import Color, Compound, Face, Pos, Rot, Solid, Wire, loft

from simulation.m3.cad import axial_hole, box, section, vertical_hole

PALETTE = {
    "commercial": "#667789", "metal": "#859bad", "polymer": "#238087",
    "guard": "#466a79", "seal": "#b78155", "heater": "#a86629",
    "fixture": "#a78f6b", "fastener": "#4d5763",
}


@dataclass
class Part:
    id: str
    name: str
    shape: object
    category: str
    material: str
    notes: list[str] = field(default_factory=list)
    dimensions: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.shape.label = f"{self.id} {self.name}"
        self.shape.color = Color(PALETTE[self.category])


def transverse_hole(x, y, z, length, radius):
    return Pos(x, y, z) * Rot(-90, 0, 0) * vertical_hole(0, 0, 0, length, radius)


def window_frame(x0, x1, y, z0, z1, clear_y, clear_z0, clear_z1):
    return box(x0, x1, -y, y, z0, z1) - box(x0 - 1, x1 + 1, -clear_y, clear_y, clear_z0, clear_z1)


def cylinder_pattern(shape, points, generator, start, length, radius):
    return shape.cut(*(generator(start, a, b, length, radius) for a, b in points))


def screen(x, width, height, mid, pitch, wire, holes, clip=False):
    """Flat equivalent of two interlaced round wire families. One solid proxy."""
    count_y = floor((width - wire) / pitch)
    count_z = floor((height - wire) / pitch)
    strands = []
    for i in range(count_y + 1):
        y = (i - count_y / 2) * pitch
        strands.append(box(x, x + wire, y - wire / 2, y + wire / 2,
                           mid - height / 2, mid + height / 2))
    for i in range(count_z + 1):
        z = mid + (i - count_z / 2) * pitch
        strands.append(box(x, x + wire, -width / 2, width / 2, z - wire / 2, z + wire / 2))
    grid = strands[0].fuse(*strands[1:])
    if clip:
        grid = grid.intersect(axial_hole(x - .1, 0, mid, wire + .2, width / 2))
    if holes:
        grid = cylinder_pattern(grid, holes, axial_hole, x - .1, wire + .2, 2.2)
    return max(grid.solids(), key=lambda solid: solid.volume)


def make_parts(p):
    rev = p["revision"]
    length, width, height = (p[k] for k in ("sink_length", "sink_width", "sink_height"))
    if not (58 <= length <= 62 and 58 <= width <= 62 and 20 <= height <= 22 and
            .30 <= p["tip_gap"] <= .90 and 21 <= p["plenum"] <= 24 and
            .0 < p["screen_pitch"] - p["screen_wire"] <= 4):
        raise ValueError("M4 fit parameters outside detailed-design limits")
    base = p["sink_base"]
    xmid, half = length / 2, width / 2
    lip, rail, foot = half + 6, half + 3, half + 9.5
    plate_half = half + 13
    roof = height + p["tip_gap"]
    front = -p["plenum"]
    fan = front - p["fan_length"]
    cz = p["fan_axis_z"]
    zp = cz + 25
    zm = cz - 25
    fan_holes = list(product((-25., 25.), (zm, zp)))
    end_holes = list(product((-rail, rail), (7., 17.)))
    mount_xy = list(product((8., length - 8.), (-rail, rail)))
    sink_xy = list(product((xmid - p["sink_hole_pitch"] / 2, xmid + p["sink_hole_pitch"] / 2),
                           (-p["sink_hole_pitch"] / 2, p["sink_hole_pitch"] / 2)))
    heat_xy = list(product((xmid - p["heater_pitch_x"] / 2, xmid + p["heater_pitch_x"] / 2),
                           (-p["heater_pitch_y"] / 2, p["heater_pitch_y"] / 2)))
    heater_transform = Pos(xmid, 0, 0) * Rot(0, 0, 90) * Pos(-xmid, 0, 0)
    heater_points = lambda points: [(xmid-y, x-xmid) for x, y in points]
    foot_xy = list(product((3., length - 3.), (-foot, foot)))
    shield_x = (-9., length + 9.)
    front_cap_z, rear_cap_z = -16., -16.
    cap_mounts = [(shield_x[0]+5., front_cap_z), (shield_x[1]-5., rear_cap_z)]
    shield_half = plate_half + 0.2
    stand_x = (12., length - 12.)
    parts = {}

    def put(id, name, shape, category, material, dimensions=(), notes=()):
        parts[id] = Part(id, name, shape, category, material, list(notes), list(dimensions))

    def bolt_set(id, name, points, shank, head, length_mm, head_depth, start,
                 axis="z", sense=1):
        # Counterbores, rings and tool paths are handled by the mating part.
        bodies = []
        for a, b in points:
            local = vertical_hole(0, 0, 0, length_mm, shank / 2).fuse(
                vertical_hole(0, 0, -head_depth, head_depth, head / 2))
            if axis == "x":
                body = Pos(start, a, b) * Rot(0, sense * 90, 0) * local
            elif axis == "y":
                body = Pos(a, start, b) * Rot(-sense * 90, 0, 0) * local
            else:
                body = Pos(a, b, start) * (local if sense == 1 else Rot(180, 0, 0) * local)
            bodies.append(body)
        put(id, name, Compound(children=bodies), "fastener", "steel envelope")

    plate = box(0, length, -plate_half, plate_half, -6, 0)
    for points, radius, z, depth in ((sink_xy, 1.25, -5, 5.1),
                                     (heater_points(heat_xy), 1.25, -6.1, 5.1),
                                     (mount_xy + foot_xy, 1.5, -5, 5.1)):
        plate = plate.cut(*(vertical_hole(x, y, z, depth, radius) for x, y in points))
    for x in stand_x:
        plate -= transverse_hole(x, -plate_half - .1, -3, 5.1, 1.5)
        plate -= transverse_hole(x, plate_half - 5, -3, 5.1, 1.5)
    put("A01", "Spreader and foundation", plate, "metal", "6061-T6 aluminum flat bar 6 mm",
        [f"Blank {length:.2f} X x {2*plate_half:.2f} Y x 6.00",
         "A = top sink seat. B = X0 face. C = Y centerplane.",
         f"4X M2.5 x 0.45 from A, 4.0 min full thread, X {sink_xy[0][0]:.2f}/{sink_xy[-1][0]:.2f}, Y +/-{sink_xy[-1][1]:.2f}",
         f"4X M2.5 x 0.45 from underside, 3.0 min engaged thread, X {xmid-p['heater_pitch_y']/2:.2f}/{xmid+p['heater_pitch_y']/2:.2f}, Y +/-{p['heater_pitch_x']/2:.2f}",
         f"4X M3 x 0.5 from A, X 8.00/{length-8:.2f}, Y +/-{rail:.2f}; 4X M3 x 0.5, X 3.00/{length-3:.2f}, Y +/-{foot:.2f}",
         f"2X M3 x 0.5 each side, X 12.00/{length-12:.2f}, Z -3.00, drill 5.0 deep, 4.0 min full thread"],
        ["Contact faces flat within 0.08 over the contact area; target Ra <=3.2 um. Spot blue to inspect.",
         "M2.5 pilot Ø2.05; M3 pilot Ø2.50. Plug or bottoming tap; use depth stop. Deburr.",
         "Location +/-0.10. Transfer bare-sink bore pattern only at M4C. No drilling into stock fins."])

    shell_outer = loft([section(front, 60.0, cz - 30, cz + 30),
                        section(0, 2*lip, 0.0, roof + 2.5)], ruled=True)
    duct_air = loft([section(front - .2, 56., cz - 28, cz + 28, circle=True),
                     section(0.02, width, base, roof)], ruled=False)
    flange = box(front, front + 4, -30, 30, cz - 30, cz + 30)
    duct = shell_outer.fuse(flange)
    for sign in (-1, 1):
        pad = box(-4, 5, lip, plate_half, 0, 3)
        root = box(-4, 0, lip - 3, lip + .01, 0, 3)
        if sign < 0:
            pad, root = Rot(0, 0, 180) * pad, Rot(0, 0, 180) * root
            pad, root = Pos(1, 0, 0) * pad, Pos(-4, 0, 0) * root
            pad = Pos(0, 0, 0) * pad
        duct = duct.fuse(pad, root)
    duct -= duct_air
    duct = cylinder_pattern(duct, fan_holes, axial_hole, front - .1, 5., 2.25)
    for y, z in fan_holes:
        # Open pockets at the back flange for washers, hex nuts and a slim socket.
        duct -= axial_hole(front + 4, y, z, 8, 4.6)
    for sign in (-1, 1):
        duct -= vertical_hole(3, sign*foot, -.1, 3.2, 1.65)
    duct -= vertical_hole(-11, 0, 13, 30, 1.)
    duct -= transverse_hole(-5, lip - 13, 10, 18, .75)
    put("A02", "Fan transition", duct, "polymer", "Unfilled ASA, FDM",
        [f"Face X {front:.2f} to 0.00; 60 square fan face; CY 0, CZ {cz:.2f}; 56 dia entry",
         f"Exit clear {width:.2f} x {roof-base:.2f}, lower Z {base:.2f}; exit lip 2.5 top, 6 each side",
         f"4X Ø4.50 on 50 x 50; 4.00 flange; rear nut tool pocket Ø9.20",
         f"2X Ø3.30 vertical, X 3.00, Y +/-{foot:.2f}; 3 mm foot",
         "Tin Ø2.00 at X -11, Y0 from top. Pressure Ø1.50 at X -5, Z10 on +Y wall."],
        ["Print fan flange flat on bed with sealed 4 perimeters and 0.20 mm layers. The CAD loft is the shape master.",
         "Clear/tidy holes by hand. Inspect throat, foot flatness, ribs and tool access. Optical/plug check for through holes.",
         "Seal fan and rail butt seams externally. Limit print-seat temperature to 65 C, measured during commissioning."])

    for sign, suffix in ((1, "R"), (-1, "L")):
        lo, hi = sorted((sign * half, sign * lip))
        side = box(0, length, lo, hi, 0, roof)
        side = side.cut(*(vertical_hole(x, sign * rail, -.1, roof + .2, 1.65)
                          for x in (8., length - 8.)))
        if sign > 0:
            side -= transverse_hole(length - 2, half - .1, 10, 7, .75)
            side -= transverse_hole(xmid, half - .1, base / 2, 7, .75)
        put(f"A03{suffix}", f"Shroud side {suffix}", side, "polymer", "Unfilled ASA, FDM",
            [f"{length:.2f} x 6.00 x {roof:.2f}; 2X Ø3.30 through height, centered in width, X 8/{length-8:.2f}",
             "Right only: Ø1.50 pressure tap X L-2, Z10; Ø1.50 base TC at X L/2, Z1.40."],
            ["Print on the long face. Drill to final diameter after printing. Hold lid-side face flat 0.15.",
             "Cold-fit height by printed parameter or full-length shim. Do not use the fin tips to locate lid."])

    lid = box(0, length, -lip, lip, roof, roof + 1.5)
    lid = lid.cut(*(vertical_hole(x, y, roof - .1, 1.7, 1.65) for x, y in mount_xy))
    put("A04", "Removable shroud lid", lid, "metal", "5052-H32 sheet 1.5 mm",
        [f"{length:.2f} x {2*lip:.2f} x 1.50; 4X Ø3.30, X 8/{length-8:.2f}, Y +/-{rail:.2f}; centers ±0.10"],
        ["Sheet shear or saw. Flat within 0.20 unloaded. Remove burrs on both faces. H04 requires M3×30 cut to roof height + 5.5 mm."])

    spacer = 5.0
    intake = box(fan - spacer, fan, -30, 30, cz - 30, cz + 30)
    intake -= axial_hole(fan - spacer - .1, 0, cz, spacer + .2, 28)
    intake = cylinder_pattern(intake, fan_holes, axial_hole, fan - spacer - .1, spacer + .2, 2.25)
    put("A05", "Inlet spacer and bezel", intake, "polymer", "Unfilled ASA, FDM",
        ["60 x 60 x 5.00; centered Ø56.00 plus 4X Ø4.50 on 50 x 50"],
        ["Place between Delta inlet and captured screen. Flat within 0.25. Check 4 mm probe reach."])

    meshx = fan - spacer - 1.4
    bezel = box(meshx - 1.4, meshx, -30, 30, cz - 30, cz + 30)
    bezel -= axial_hole(meshx - 1.5, 0, cz, 1.7, 28)
    bezel = cylinder_pattern(bezel, fan_holes, axial_hole, meshx - 1.5, 1.7, 2.25)
    put("A06", "Inlet screen keeper", bezel, "metal", "5052-H32 sheet 1.4 mm nominal",
        ["60 x 60 x 1.4; centered Ø56.00; 4X Ø4.50 on 50 x 50"],
        ["Use fly cutter with securely clamped backing, hole saw or waterjet. Deburr inside diameter.",
         "Screen sits between this keeper and A05. Purchased woven thickness nominal 1.27."])
    put("A08I", "Inlet mesh blank", screen(meshx + .1, 60, 60, cz, p["screen_pitch"], p["screen_wire"], fan_holes),
        "guard", "304 stainless woven wire, 6 mesh, wire 0.025 in",
        ["60 x 60; 4 corner clearances Ø4.40 on 50 x 50 aligned to A06"],
        ["Maximum opening dimension 4.00, nominal 3.60. All wire ends covered by sandwich rim."])

    exhaust = window_frame(length, length + 4, lip, 0, roof + 1.5, half, base, roof)
    for sign in (-1, 1):
        lo, hi = sorted((sign * lip, sign * plate_half))
        lo_root, hi_root = sorted((sign * (lip - 3), sign * (lip + .01)))
        exhaust = exhaust.fuse(box(length - 5, length + 4, lo, hi, 0, 3),
                               box(length, length + 4, lo_root, hi_root, 0, 3))
        exhaust -= vertical_hole(length - 3, sign * foot, -.1, 3.2, 1.65)
    exhaust = cylinder_pattern(exhaust, end_holes, axial_hole, length + .9, 3.2, 1.5)
    put("A07", "Rear screen support", exhaust, "polymer", "Unfilled ASA, FDM",
        [f"Rear plane X L+4; outer {2*lip:.2f} x {roof+1.5:.2f}; clear {width:.2f} x {roof-base:.2f}",
         f"2X vertical Ø3.30, X L-3, Y +/-{foot:.2f}; 4X M3 tapped from rear, Y +/-{rail:.2f}, Z 7/17"],
        ["Use 4 mm local solid infill at tapped bosses. M3×6 keeper screws, engage ≥3 mm without breaking into fin space.",
         "Inspect mesh capture and seam reach. Leave clearance at lower support feet."])
    rear_meshx = length + 4.1
    put("A08O", "Exhaust mesh blank",
        screen(rear_meshx, 2*lip, roof+1.5, (roof+1.5)/2, p["screen_pitch"], p["screen_wire"], end_holes),
        "guard", "304 stainless woven wire, 6 mesh, wire 0.025 in",
        [f"{2*lip:.2f} x {roof+1.5:.2f}; 4 corner clearances Ø4.40 on keeper pattern"],
        ["All cut wire ends must be captured. Upper bound 4.00 on clear aperture."])
    rear = window_frame(length + 5.4, length + 6.9, lip, 0, roof + 1.5, half, base, roof)
    rear = cylinder_pattern(rear, end_holes, axial_hole, length + 5.3, 1.7, 1.65)
    put("A09", "Exhaust screen keeper", rear, "metal", "5052-H32 sheet 1.5 mm",
        [f"{2*lip:.2f} x {roof+1.5:.2f}; window {width:.2f} x {roof-base:.2f}, bottom Z {base:.2f}",
         f"4X Ø3.30, Y +/-{rail:.2f}, Z 7/17. Internal corners R2 max."],
        ["Drill window corners and nibble/saw to straight lines. Clamp across backing on drill press."])

    left, right = shield_x
    shield = box(left, right, -shield_half - 1.2, shield_half + 1.2, -28., -.5)
    shield -= box(left - 1, right + 1, -shield_half, shield_half, -26.8, .5)
    for x in stand_x:
        shield -= transverse_hole(x, -shield_half - 2, -3, 4, 1.65)
        shield -= transverse_hole(x, shield_half - 1, -3, 4, 1.65)
    for x, z in cap_mounts:
        for y in (-shield_half - 2, shield_half - 1.5):
            shield -= transverse_hole(x, y, z, 4, 1.65)
    put("A10", "Lower terminal and hot-surface tray", shield, "metal", "5052-H32 sheet 1.2 mm",
        [f"L {right-left:.2f}; outside across flats {2*(shield_half+1.2):.2f}; height 27.50",
         f"2X Ø3.30 each side, X 12/{length-12:.2f}, Z -3.00 from global datum",
         f"2X Ø3.30 each side, (X,Z) ({left+5:.2f},-16.00), ({right-5:.2f},-16.00)",
         "2 bends 90 +/-1 deg, inside R1.5 nominal; 0.4 mm nominal total plate-side clearance"],
        ["Square-corner CAD represents envelope. Form using coupon-established deduction, K=0.40 start.",
         "Final inside width at Z -3: 86.30 to 86.65 for 86.00 plate. Gauge on a dummy blank before drilling.",
         "Form floor toward sidewalls. Fasten on adapter edge. No sharp edges or open fastener holes."])

    for is_rear in (False, True):
        edge_x = -(right-length) if is_rear else left
        crown = -6.0 if is_rear else -12.3
        inner = box(edge_x, edge_x+1.2, -shield_half, shield_half, -26.8, crown)
        profile = [(edge_x, crown), (0, -6.)]
        coordinates = [(x, -shield_half, z) for x, z in profile]
        coordinates += [(x, -shield_half, z-1.2) for x, z in reversed(profile)]
        top_profile = Face(Wire.make_polygon(coordinates, close=True))
        inner = inner.fuse(Solid.extrude(top_profile, (0, 2*shield_half, 0)),
                           box(edge_x, edge_x+8., shield_half - 1.2, shield_half, -25.8, crown-1.5),
                           box(edge_x, edge_x+8., -shield_half, -shield_half + 1.2, -25.8, crown-1.5))
        if is_rear:
            inner = Pos(length, 0, 0) * Rot(0, 0, 180) * inner
            for y in (-19., 19.):
                inner -= axial_hole(right - 1.4, y, -16.5, 1.6, 4)
        x, mount_z = cap_mounts[1 if is_rear else 0]
        for y in (-shield_half - 2, shield_half - 1.5):
            inner -= transverse_hole(x, y, mount_z, 4, 1.65)
        put("A11R" if is_rear else "A11F", "Rear lead cap" if is_rear else "Front end cap", inner,
            "metal", "5052-H32 sheet 1.2 mm",
            [f"Face {2*shield_half:.2f} across; height {26.8+crown:.2f}; side lips 8.00",
             f"2X Ø3.30 side lips at 5.00 from end face, Z {mount_z:.2f} in assembly",
             "Rear: 2X Ø8.00, Y +/-19.00, Z -16.50; top lip 9.00, bend 90 deg" if is_rear else
             f"Front: rise 6.30 over run 9.00; inside included angle {90+degrees(atan(6.3/9)):.1f} deg at face.",
             "Side bends 90 +/-1 deg, inside R1.5; use bend relief 2.7 x 2.7 max at seams"],
            ["Top surface slips under edge of foundation. Face overlaps bottom tray; check reach at formed corners.",
             "Rear cap holes require fitted high-temp grommets, captive inserts for routing and secondary cable restraint."])

    for sign, suffix in ((1, "R"), (-1, "L")):
        x0 = heat_xy[-1][0] - 5 if sign > 0 else heat_xy[0][0] - 5
        y0, y1 = sorted((sign * 7.5, sign * 21.5))
        transfer = box(x0, x0 + 10, y0, y1, -10.2, -8.7)
        transfer -= vertical_hole(x0 + 5., sign * 10.7, -10.3, 1.7, 1.45)
        transfer -= vertical_hole(x0 + 5., sign * 18.5, -10.3, 1.7, 1.45)
        put(f"A12{suffix}", f"Switch transfer tab {suffix}", heater_transform*transfer, "metal", "C110 copper 1.5 mm",
            ["10 x 14 x 1.5; 2X Ø2.90 on width centerline, 3.20/11.00 from inside edge"],
            ["One face contacts case flange over at least 5 mm length. Polish, deburr and check no screw rocking.",
             "Use small grease wipe on both contacts. Prove switch orientation, protected hotspot and thermal lag in M5."])
        # The switch's leads point toward the midpoint of the heater's long axis.
        # TO-220 body, attachment tab and insulated pin sweep are conservative boxes.
        cx, cy = x0+5., sign*18.5
        toward = -sign
        shell_x = sorted((cx-3.5*toward, cx+14*toward))
        pins_x = sorted((cx+13.95*toward, cx+23*toward))
        sw = box(*shell_x, cy-5.2, cy+5.2, -15.2, -10.2).fuse(
            box(*pins_x, cy-3.4, cy+3.4, -15., -12))
        sw -= vertical_hole(cx, cy, -15.3, 5.3, 1.6)
        put(f"S04{suffix}", f"TS {suffix} switch and pin keep-out", heater_transform*sw,
            "commercial", "Sensata 67L060 conservative TO-220 proxy",
            notes=["Contains case and insulated pin sweep. Verify bracket outline, pins and exact contact face at M4C."])

    for sign, suffix in ((1, "R"), (-1, "L")):
        outer = sign * (shield_half + 1.2)
        lo, hi = sorted((outer, outer + sign * 2))
        lo2, hi2 = sorted((outer, outer + sign * 14))
        leg = box(8, length - 8, lo, hi, -53, -.5).fuse(box(8, length - 8, lo2, hi2, -53, -51))
        for x in stand_x:
            leg -= transverse_hole(x, lo - .1, -3, 2.2, 1.65)
            leg -= vertical_hole(x, outer + sign*9, -53.1, 2.2, 1.8)
        put(f"A13{suffix}", f"Detachable stand angle {suffix}", leg, "fixture", "5052-H32 aluminum sheet 2 mm",
            [f"Width X {length-16:.2f}; upright 52.50; outward foot 14.00; one 90 deg bend R2",
             f"2X Ø3.30 upright 4 from both ends, 2.50 below top edge (X 12/{length-12:.2f}, Z -3.00)",
             f"2X Ø3.60 foot X 12/{length-12:.2f}, offsets 9.00 from inside vertical face"],
            ["Keep bend line parallel to X. Match-drill both brackets using tray as position reference.",
             "Use longer M3 x 7 edge screws when fixture fitted. Remove fixture for module envelope inspection."])
    board = box(-65, 85, -62, 62, -59, -53)
    for x, sign in product(stand_x, (-1, 1)):
        board -= vertical_hole(x, sign * (shield_half + 1.2 + 9), -59.1, 6.2, 1.8)
    put("A14", "Detachable stand base", board, "fixture", "Birch plywood 6 mm",
        [f"150 x 124 x 6; 4X Ø3.60, X 77/{length+53:.2f} from front; +/-{shield_half+1.2+9:.2f} from width center"],
        ["M3×12 through bolts, washers and locknuts. Recess underside for heads or fit feet.",
         "Use dry bench surface. Route and tie off cables to avoid tipping."])

    sink = box(0, length, -half, half, 0, base)
    for i in range(29):
        y = -28.25 + 2*i
        sink = sink.fuse(box(0, length, y, y+.5, base, height))
    for x, y in sink_xy:
        sink -= vertical_hole(x, y, -.1, base+.2, p["sink_bore_proxy"]/2)
        sink -= vertical_hole(x, y, base, height-base+.1, 2.6)
    put("S01", "Wakefield skived sink", sink, "commercial", "SKV606021-AL",
        notes=["Nominal catalog and M3 fin proxy; apparent bore and fin corner tool corridors are provisional."])

    fan_body = box(fan, front, -30, 30, cz-30, cz+30)
    fan_body -= axial_hole(fan-.1, 0, cz, p["fan_length"]+.2, 28)
    fan_body = cylinder_pattern(fan_body, fan_holes, axial_hole, fan-.1, p["fan_length"]+.2, 2.25)
    put("S02", "Delta axial fan frame", fan_body, "commercial", "AFB0612SH-AF00",
        notes=["Nominal mounting proxy. The entire bore has rotor reach restrictions."])

    heater = box(xmid - 24.55, xmid + 24.55, -14, 14, -8.65, -6.05)
    heater = heater.fuse(box(xmid-24.55, xmid+24.55, -7.1, 7.1, -20.85, -8.65),
                         box(xmid-36.25, xmid+36.25, -1.6, 1.6, -16, -14.7))
    heater = heater.cut(*(vertical_hole(x, y, -8.75, 2.8, 1.6) for x, y in heat_xy))
    put("S03", "Ohmite wirewound heater", heater_transform*heater, "heater", "HS50 6R8 J",
        notes=["Nominal flange and terminal keep-out. Supplier test heatsink conditions govern catalog power."])

    for id, tip in (("S05L", xmid-36.25), ("S05R", xmid+36.25)):
        outer = box(tip-.85 if id.endswith("L") else tip-4.0,
                    tip+.85 if id.endswith("R") else tip+4.0, -2.35, 2.35, -16.85, -13.85)
        put(id, "Insulated terminal envelope", heater_transform*(outer-heater), "commercial", "Silicone/fiberglass boot proxy",
            notes=["No more than 0.85 mm axial overhang beyond the lug tip. Lead bends go transverse."])

    for sign, suffix in ((1, "R"), (-1, "L")):
        # Edge fillers remain compliant and clear the sink fastener head corridor.
        y0, y1 = sorted((sign * 28.55, sign * half))
        seal = box(0, length, y0, y1, base, roof)
        for x, y in sink_xy:
            seal -= vertical_hole(x, y, base - .1, roof-base+.2, 2.6)
        put(f"A15{suffix}", f"Edge filler strip {suffix}", seal, "seal", "Closed-cell high-temperature silicone",
            [f"Length {length:.2f}; nominal width {half-28.55:.2f}; height {roof-base:.2f}; notch to clear anchors"],
            ["Cut to actual measured gap. Fit without pressing or drawing down on fins. Side leakage check in M5."])

    bolt_set("H01", "Sink screws M2.5 x 6", sink_xy, 2.5, 4.5, 6, 1.7, base, sense=-1)
    shorter = [pt for pt in heat_xy if (pt[0] - xmid) * pt[1] < 0]
    longer = [pt for pt in heat_xy if pt not in shorter]
    bolt_set("H02", "Heater screws M2.5 x 6", heater_points(shorter), 2.5, 4.5, 6, 1.7, -8.65)
    bolt_set("H03", "Heater screws M2.5 x 8", heater_points(longer), 2.5, 4.5, 8, 1.7, -10.2)
    bolt_set("H04", "Roof screws M3 x 27 effective", mount_xy, 3, 5.5, roof+5.5, 2, roof+1.5, sense=-1)
    bolt_set("H05", "Foot screws M3 x 7", foot_xy, 3, 5.5, 7, 2, 3, sense=-1)
    bolt_set("H06", "Fan M3 x 45 through screws", fan_holes, 3, 8.9, 45, 3.2, meshx-1.4, axis="x")
    nut_proxies = []
    for y, z in fan_holes:
        nut_proxies.append(axial_hole(front+4, y, z, 4.8, 3.75)
                           - axial_hole(front+3.9, y, z, 5, 1.5))
    put("H09", "Fan nut and washer proxies", Compound(children=nut_proxies), "fastener", "steel")
    bolt_set("H07", "Rear keeper screws M3 x 6", end_holes, 3, 5.5, 6, 2, length+6.9, axis="x", sense=-1)
    for sign, suffix in ((1, "R"), (-1, "L")):
        bolt_set(f"H08{suffix}", "Tray edge screws M3 x 5", [(x, -3) for x in stand_x], 3, 5.5, 5, 2,
                 sign*(shield_half+1.2), axis="y", sense=-sign)

    for sign, suffix in ((1, "R"), (-1, "L")):
        outside = sign*(shield_half+1.2)
        bolt_set(f"H10{suffix}", "End-cap M3 x 8 fastener envelopes",
                 cap_mounts, 3, 5.5, 8, 2, outside, axis="y", sense=-sign)
        bolt_set(f"H11{suffix}", "Stand replacement M3 x 7 screws",
                 [(x, -3.) for x in stand_x], 3, 5.5, 7, 2, outside+sign*2, axis="y", sense=-sign)
        parts[f"H11{suffix}"].category = "fixture"
    installed = [part for part in parts.values() if part.category != "fixture"]
    fixture = [part for part in parts.values() if part.category == "fixture"]
    on_stand = [part for part in installed if not part.id.startswith("H08")] + fixture
    return rev, parts, installed, on_stand
