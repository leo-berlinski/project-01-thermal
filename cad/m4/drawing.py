"""Model-driven vector drawings and CAD-derived illustrations."""
from copy import copy
from pathlib import Path

from build123d import Compound, GeomType, Plane, Pos, Vector, section
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from simulation.m2.cad import dimension

from .check import bounds
from .model import PALETTE

INK = HexColor("#17344a")
BLUE = HexColor("#006a75")
GRAY = HexColor("#516475")
RULE = HexColor("#c5d3db")
BACKGROUND = HexColor("#eef4f4")
DIRECTIONS = {
    "TOP": ((0, 0, 1), (0, 1, 0)),
    "BOTTOM": ((0, 0, -1), (0, -1, 0)),
    "LEFT": ((-1, 0, 0), (0, 0, 1)),
    "FRONT": ((0, -1, 0), (0, 0, 1)),
    "RIGHT": ((1, 0, 0), (0, 0, 1)),
    "ISOMETRIC": ((1, -1.4, 1.05), (0, 0, 1)),
}
SHEET_W, SHEET_H = (420, 297)


def txt(pdf, x, y, word, size=9, bold=False, color=INK):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.drawString(x*mm, y*mm, word)


def para(pdf, x, y, width, text, size=9, leading=12):
    text = text.replace("&", "&amp;").replace("<", "&lt;")
    style = ParagraphStyle("drawing", fontName="Helvetica", fontSize=size, leading=leading, textColor=INK)
    paragraph = Paragraph(text, style)
    _, height = paragraph.wrap(width*mm, 1000)
    paragraph.drawOn(pdf, x*mm, y*mm-height)
    return y-height/mm-2


def title(pdf, part_id, title_text, revision, state, page=None):
    pdf.setStrokeColor(RULE)
    pdf.setLineWidth(.55)
    pdf.rect(9*mm, 9*mm, 402*mm, 279*mm)
    pdf.setFillColor(BACKGROUND)
    pdf.rect(9*mm, 9*mm, 402*mm, 14*mm, fill=1, stroke=0)
    txt(pdf, 16, 276, "PROJECT 01  /  THERMAL MANAGEMENT MODULE", 10, True, BLUE)
    txt(pdf, 16, 263, title_text, 23, True)
    pdf.line(16*mm, 258*mm, 404*mm, 258*mm)
    convention = "THIRD-ANGLE" if part_id == "P01-000" else "VIEWS LOCALLY ORIENTED"
    txt(pdf, 16, 14, f"{part_id}    |    REV {revision}    |    mm    |    {convention}    |    SCALE AT VIEW", 9, True)
    txt(pdf, 236, 14, state, 9, True, BLUE)
    if page:
        txt(pdf, 395, 14, page, 8)
    pdf.line(20*mm, 29*mm, 40*mm, 29*mm)
    pdf.line(20*mm, 28*mm, 20*mm, 30*mm)
    pdf.line(40*mm, 28*mm, 40*mm, 30*mm)
    txt(pdf, 42, 28, "20 mm print calibration. Print at actual size. Use stated dimensions.", 7, color=GRAY)


def points(edge):
    count = 2 if edge.geom_type == GeomType.LINE else 19
    return [edge.position_at(i/(count-1)) for i in range(count)]


def projected(shape, name):
    direction, up = DIRECTIONS[name]
    target = shape.center()
    edges, _ = shape.project_to_viewport(target + Vector(*direction)*1000, viewport_up=up, look_at=target)
    return [[(v.X, v.Y) for v in points(edge)] for edge in edges]


def path_bounds(paths):
    return (min(x for line in paths for x, _ in line), min(y for line in paths for _, y in line),
            max(x for line in paths for x, _ in line), max(y for line in paths for _, y in line))


def draw_paths(pdf, paths, x, y, scale, color=INK, offsets=None, width=.52):
    if not paths:
        return 0, 0
    lo_x, lo_y, hi_x, hi_y = offsets if offsets else path_bounds(paths)
    pdf.setStrokeColor(color)
    pdf.setLineWidth(width)
    output = pdf.beginPath()
    for line in paths:
        for index, (u, v) in enumerate(line):
            move = output.lineTo if index else output.moveTo
            move((x+(u-lo_x)*scale)*mm, (y+(v-lo_y)*scale)*mm)
    pdf.drawPath(output)
    return (hi_x-lo_x)*scale, (hi_y-lo_y)*scale


def view(pdf, shape, name, x, y, scale, annotate=False, text=None):
    paths = projected(shape, name)
    w, h = draw_paths(pdf, paths, x, y, scale)
    txt(pdf, x, y-16, text or f"{name}   {'1:2' if scale == .5 else f'{scale:g}:1'}", 9, True, BLUE)
    if annotate and scale == 1:
        if w >= 5:
            dimension(pdf, (x, y), (x+w, y), -8)
        if h >= 5:
            dimension(pdf, (x+w, y), (x+w, y+h), 9)
    return w, h


def variant_status(id):
    return ("M4B CANDIDATE  /  DIRECTOR FABRICATION AUTHORIZATION REQUIRED"
            if id in {"A13L", "A13R", "A14"} else
            "M4C PROVISIONAL  /  FIT DATA AND DIRECTOR RELEASE REQUIRED")


def part_sheet(pdf, revision, part):
    title(pdf, part.id, part.name, revision, variant_status(part.id))
    shape = part.shape
    sizes = [hi-lo for lo, hi in zip(*bounds(shape))]
    thin = min(range(3), key=lambda index: sizes[index])
    if part.id in {"A11F", "A11R", "A05", "A06", "A07", "A08I", "A08O", "A09"}:
        primary = "RIGHT"
    else:
        primary = ("RIGHT", "FRONT", "TOP")[thin]
    if part.id == "A02":
        primary = "FRONT"
    alternate = {"RIGHT": "FRONT", "FRONT": "TOP", "TOP": "FRONT"}[primary]
    scale = .5 if part.id == "A14" else 1
    low_y = 58 if part.id in {"A02", "A14"} else 66
    if part.id == "A02":
        view(pdf, shape, "FRONT", 35, 173, 1, True)
        view(pdf, shape, "TOP", 35, 64, 1, True)
    else:
        view(pdf, shape, primary, 35, 154, scale, True)
        view(pdf, shape, alternate, 35, low_y, scale, True)
    if part.id == "A01":
        view(pdf, shape, "BOTTOM", 144, 154, 1)
    if part.id == "A02":
        view(pdf, shape, "LEFT", 137, 191, .5)
        view(pdf, shape, "RIGHT", 137, 133, .5)
    iso = projected(shape, "ISOMETRIC")
    lo_x, lo_y, hi_x, hi_y = path_bounds(iso)
    scale = min(0.65, 82/max(hi_x-lo_x, 1), 53/max(hi_y-lo_y, 1))
    draw_paths(pdf, iso, 143, 59, scale, GRAY)
    txt(pdf, 143, 49, "ISOMETRIC   NTS", 8, True, BLUE)
    pdf.setStrokeColor(RULE)
    pdf.line(229*mm, 41*mm, 229*mm, 248*mm)
    x, y, w = 240, 242, 157
    txt(pdf, x, y, "MATERIAL AND PROCESS", 11, True, BLUE)
    y = para(pdf, x, y-6, w, part.material, 11, 15)-6
    txt(pdf, x, y, "SIZE AND FEATURE LOCATION", 11, True, BLUE)
    y -= 6
    for item in part.dimensions:
        y = para(pdf, x, y, w, "• " + item)
    y -= 6
    txt(pdf, x, y, "FABRICATION AND INSPECTION", 11, True, BLUE)
    y -= 6
    for item in part.notes:
        y = para(pdf, x, y, w, "• " + item, 9, 12)
    tolerance = ("Unless specified, formed/profile dimensions ±0.30, hole centers ±0.20, drilled Ø +0.15/0. "
                 "Machined A01 blank ±0.20, hole locations as stated. Edges broken 0.2 max on metal."
                 if part.category != "polymer" else
                 "Printed profiles ±0.35 until fit-confirmed. Reamed holes +0.15/0. Mounting faces flat within 0.25 unless specified.")
    y = para(pdf, x, y-4, w, tolerance, 8.5, 11)
    if y < 42:
        raise ValueError(f"Drawing notes overflow for {part.id}")
    pdf.showPage()


def transverse_section(pdf, parts, x, y):
    p = Plane(origin=(30, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    faces = [(a.id, section(a.shape, section_by=p).faces()) for a in parts
             if a.id in {"A01", "A03L", "A03R", "A04", "A10", "A15L", "A15R", "S01", "S03"}]
    for part_id, face_list in faces:
        for face in face_list:
            lines = [[(v.Y, v.Z) for v in points(edge)] for edge in face.edges()]
            color = BLUE if part_id in {"A01", "A04", "S03"} else INK
            draw_paths(pdf, lines, x, y, 2, color, (-45, -28, 45, 24))
    txt(pdf, x, y-9, "SECTION A-A   2:1   X 30.00", 9, True, BLUE)
    txt(pdf, x+115, y-9, "FIN-TIP DETAIL AT RIGHT", 8, color=GRAY)
    # Geometric cutaway detail derived from the two model faces.
    a04 = next(a for a in parts if a.id == "A04")
    core = next(a for a in parts if a.id == "S01")
    z1 = bounds(a04.shape)[0][2]
    z0 = bounds(core.shape)[1][2]
    base_y = y+18
    pdf.setStrokeColor(INK)
    pdf.setLineWidth(.7)
    pdf.rect((x+194)*mm, (base_y+8*(z1-z0))*mm, 22*mm, 12*mm)
    pdf.rect((x+203)*mm, (base_y-18)*mm, 4*mm, 18*mm)
    for cy in (base_y, base_y+8*(z1-z0)):
        pdf.setStrokeColor(BLUE)
        pdf.line((x+217)*mm, cy*mm, (x+226)*mm, cy*mm)
    pdf.line((x+224)*mm, base_y*mm, (x+224)*mm, (base_y+8*(z1-z0))*mm)
    txt(pdf, x+191, base_y-25, f"DETAIL   8:1   GAP {z1-z0:.2f}", 8, True, BLUE)


def assembly_sheets(pdf, revision, parts, installed, fixture, record):
    title(pdf, "P01-000", "Cooling module assembly", revision, "M4C PROVISIONAL  /  VERIFY COMMERCIAL FIT", "1/3")
    shape = Compound(children=[copy(p.shape) for p in installed if p.id not in {"A08I", "A08O"}])
    view(pdf, shape, "TOP", 35, 143, 1, True)
    view(pdf, shape, "FRONT", 35, 61, 1, True)
    view(pdf, shape, "RIGHT", 195, 61, 1, True)
    # X=30 section position relative to the full visible top extents.
    line = 35 + 30 - bounds(shape)[0][0]
    pdf.setStrokeColor(BLUE)
    pdf.setDash(5, 3)
    pdf.line(line*mm, 146*mm, line*mm, 232*mm)
    pdf.setDash()
    txt(pdf, line+2, 240, "A", 10, True, BLUE)
    txt(pdf, line+2, 141, "A", 10, True, BLUE)
    txt(pdf, 302, 240, "INSTALLED ENVELOPE", 11, True, BLUE)
    observed = " × ".join(f"{v:.1f}" for v in record["envelope_mm"])
    y = para(pdf, 302, 234, 91, observed + " mm from nominal rigid model.", 10)
    for note in ("Airflow runs along +X. X0 is the stock fin inlet face. Z0 is the sink seating plane.",
                 "Air screens are suppressed in these orthographic views for legibility. Keepers remain shown.",
                 "Part positions and stand option are shown on sheets 2 and 3.",
                 "Electrical bench box and loose leads are outside this assembly."):
        y = para(pdf, 302, y-3, 91, note)
    pdf.showPage()

    title(pdf, "P01-000", "Section and equipment interfaces", revision,
          "M4C PROVISIONAL  /  VERIFY COMMERCIAL FIT", "2/3")
    transverse_section(pdf, installed, 33, 100)
    y = 232
    for note in ("A04 sits on A03 rails with a nominal 0.60 mm clearance to S01 fin tips. Measure every row at both ends.",
                 "A01 retains S01 through stock base bores. TS1/TS2 attach by separate copper tabs to S03 flanges.",
                 "Heater terminals face the two tray sidewalls. The sloped A11F top return closes the guard below the duct.",
                 "A15 edge fillers are cut to measured lateral clearance and loaded lightly. Do not set height on fins."):
        y = para(pdf, 34, y, 180, note, 10, 13)
    stand = Compound(children=[copy(a.shape) for a in fixture if a.id not in {"A08I", "A08O"}])
    view(pdf, stand, "ISOMETRIC", 281, 125, .70, text="WITH DETACHABLE STAND   NTS")
    txt(pdf, 285, 88, "FIXTURE P01-001", 10, True, BLUE)
    para(pdf, 285, 82, 111, f"A13 L/R stand angles and A14 base. Envelope with stand: "
         f"{' × '.join(f'{n:.1f}' for n in record['with_fixture_mm'])} mm. "
         "Bench interface is detachable. Install the longer H11 edge fasteners for commissioning.", 9)
    pdf.showPage()

    title(pdf, "P01-000", "Exploded assembly and parts list", revision,
          "M4C PROVISIONAL  /  SEE BUILD SEQUENCE", "3/3")
    ensemble = [p for p in installed if p.category != "fastener"]
    rows_per_col = (len(ensemble)+1)//2
    for index, part in enumerate(ensemble):
        col = index // rows_per_col
        row = index % rows_per_col
        txt(pdf, 33 + col*187, 101-row*4.85, f"{part.id:<6}   {part.name}", 8.1)
    output_quick_illustration(pdf, ensemble, 30, 112, 355, 130, "exploded")
    for label, x, y in (("A06 / A08I / A05", 43, 206), ("S02 / A02", 133, 233),
                        ("A04 / A03L/R", 224, 240), ("A07-A09", 313, 229),
                        ("A10 / A11F/R", 230, 119), ("S03 / S04 / A12", 311, 146)):
        txt(pdf, x, y, label, 9, True, BLUE)
    txt(pdf, 250, 37, "Hardware sets H01-H11 and exact quantities in the BOM.", 8, color=GRAY)
    pdf.showPage()


SPLITS = {
    "A02": (-13., 0, 0), "A03L": (0, -13., 10), "A03R": (0, 13., 10), "A04": (0, 0, 27.),
    "A05": (-42., 0, 0), "A06": (-70., 0, 0), "A07": (17., 0, 0),
    "A08I": (-58., 0, 0), "A08O": (30., 0, 0), "A09": (41., 0, 0),
    "A10": (0, 0, -35.), "A11F": (-19., 0, -24.), "A11R": (21., 0, -24.),
    "A12L": (0, -9., -16.), "A12R": (0, 9., -16.), "A15L": (0, -2., 18.), "A15R": (0, 2., 18.),
    "S01": (0, 0, 9.), "S02": (-27., 0, 0), "S03": (0, 0, -15.),
    "S04L": (0, -12., -21.), "S04R": (0, 12., -21.),
    "S05L": (0, -7., -21.), "S05R": (0, 7., -21.),
}


def output_quick_illustration(pdf, parts, x, y, w, h, kind):
    """Vector outlines from CAD projected consistently into a shared view."""
    normal = Vector(1.08, -1.8, 1.15).normalized()
    right = Vector(0, 0, 1).cross(normal).normalized()
    up = normal.cross(right)
    draw = []
    for part in parts:
        shift = SPLITS.get(part.id, (0, 0, 0)) if kind == "exploded" else (0, 0, 0)
        geometry = Pos(*shift)*part.shape
        center = geometry.center()
        visible, _ = geometry.project_to_viewport(center + normal*1000, viewport_up=up, look_at=center)
        a, b = center.dot(right), center.dot(up)
        paths = [[(v.X+a, v.Y+b) for v in points(edge)] for edge in visible]
        draw.append((center.dot(normal), part, paths))
    common = path_bounds([line for _, _, paths in draw for line in paths])
    lo_x, lo_y, hi_x, hi_y = common
    scale = min(w/(hi_x-lo_x), h/(hi_y-lo_y))
    offset = (x+(w-(hi_x-lo_x)*scale)/2, y+(h-(hi_y-lo_y)*scale)/2)
    for _, part, paths in sorted(draw, key=lambda v: v[0]):
        draw_paths(pdf, paths, *offset, scale, HexColor(PALETTE[part.category]), common, .43)


def render(revision, parts, installed, fixture, record, output: Path):
    pdf = Canvas(str(output/"Manufacturing_drawings.pdf"), pagesize=landscape(A3), invariant=1)
    pdf.setAuthor("Project 01 Engineering")
    pdf.setTitle(f"Manufacturing drawings revision {revision}")
    for part in parts.values():
        if part.id.startswith("A"):
            part_sheet(pdf, revision, part)
    pdf.save()
    pdf = Canvas(str(output/"Assembly_drawings.pdf"), pagesize=landscape(A3), invariant=1)
    pdf.setAuthor("Project 01 Engineering")
    assembly_sheets(pdf, revision, parts, installed, fixture, record)
    pdf.save()
