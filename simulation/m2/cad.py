"""Build123d STEP and model-driven vector drawing."""
from math import hypot

from build123d import Align, Box, Compound, Pos, Unit, Vector, export_step, import_step
import numpy as np
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .common import require, write_json


INK = "#142c40"
ACCENT = "#176785"


def measure(solid):
    bounds = solid.bounding_box()
    return {
        "valid": bool(solid.is_valid),
        "closed_shells": all(shell.wrapped.Closed() for shell in solid.shells()),
        "bounds_mm": [list(bounds.min), list(bounds.max)],
        "volume_mm3": float(solid.volume),
    }


def check(solid, expected_bounds):
    measured = measure(solid)
    expected_volume = np.prod(np.diff(expected_bounds, axis=0))
    require(measured["valid"] and measured["closed_shells"], "Open or invalid STEP solid")
    require(np.allclose(measured["bounds_mm"], expected_bounds, rtol=1e-7, atol=1e-6),
            "STEP body bounds or placement changed")
    require(np.isclose(measured["volume_mm3"], expected_volume, rtol=1e-7, atol=0),
            "STEP body volume or unit scale changed")
    return measured


def model_edges(shapes, direction, up):
    for shape in shapes:
        target = shape.center()
        camera = target + 1000 * Vector(*direction)
        visible, _ = shape.project_to_viewport(camera, viewport_up=up, look_at=target)
        for edge in visible:
            points = [edge.position_at(t) for t in (0, 1)]
            yield [(point.X, point.Y) for point in points]


def orthographic(shapes, coordinates):
    segments = set()
    for shape in shapes:
        for edge in shape.edges():
            endpoints = tuple(sorted(coordinates(edge.position_at(t)) for t in (0, 1)))
            segments.add(endpoints)
    return sorted(segments)


def view(pdf, ox, oy, scale, segments, normalize=False):
    segments = list(segments)
    shift_x, shift_y = (0, 0)
    if normalize:
        shift_x = min(x for edge in segments for x, y in edge)
        shift_y = min(y for edge in segments for x, y in edge)
    pdf.setStrokeColor(HexColor(INK))
    pdf.setLineWidth(.85)
    for (x1, y1), (x2, y2) in segments:
        if hypot(x2 - x1, y2 - y1) > 1e-7:
            pdf.line((ox + scale * (x1 - shift_x)) * mm, (oy + scale * (y1 - shift_y)) * mm,
                     (ox + scale * (x2 - shift_x)) * mm, (oy + scale * (y2 - shift_y)) * mm)


def dimension(pdf, start, stop, offset):
    x1, y1 = start
    x2, y2 = stop
    horizontal = abs(y1 - y2) < 1e-8
    dx, dy = (0, offset) if horizontal else (offset, 0)
    pdf.setStrokeColor(HexColor(ACCENT))
    pdf.setFillColor(HexColor(ACCENT))
    pdf.setLineWidth(.45)
    for x, y in (start, stop):
        pdf.line((x + .1 * dx) * mm, (y + .1 * dy) * mm,
                 (x + 1.18 * dx) * mm, (y + 1.18 * dy) * mm)
    pdf.line((x1 + dx) * mm, (y1 + dy) * mm, (x2 + dx) * mm, (y2 + dy) * mm)
    for x, y in ((x1 + dx, y1 + dy), (x2 + dx, y2 + dy)):
        pdf.line((x - .8) * mm, (y - .8) * mm, (x + .8) * mm, (y + .8) * mm)
    value = f"{hypot(x2 - x1, y2 - y1):.2f}"
    pdf.setFont("Helvetica", 8)
    if horizontal:
        pdf.drawCentredString((x1 + x2) / 2 * mm, (y1 + dy + 1) * mm, value)
    else:
        pdf.saveState()
        if abs(y2 - y1) < 8:
            pdf.drawString((x1 + 1.18 * dx + 1.5) * mm, ((y1 + y2) / 2 - 1) * mm, value)
        else:
            pdf.translate((x1 + dx - 1) * mm, (y1 + y2) / 2 * mm)
            pdf.rotate(90)
            pdf.drawCentredString(0, 0, value)
        pdf.restoreState()


def drawing(path, case, physical):
    solid, cover = physical
    bounds = np.array(measure(solid)["bounds_mm"])
    cover_bounds = np.array(measure(cover)["bounds_mm"])
    length, base, span = (bounds[1] - bounds[0]).tolist()
    gap = cover_bounds[0, 1]
    lid = cover_bounds[1, 1] - gap
    pdf = canvas.Canvas(str(path), pagesize=(297 * mm, 210 * mm), invariant=1)
    pdf.setTitle(f"M2 channel coupon drawing | {case.case_id}")
    pdf.setAuthor("Project 01 Engineering")
    pdf.setStrokeColor(HexColor(INK))
    pdf.rect(9 * mm, 9 * mm, 279 * mm, 192 * mm)
    pdf.setFillColor(HexColor(INK))
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(16 * mm, 187 * mm, "Planar channel coupon")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(16 * mm, 180 * mm, "M2 TOOLCHAIN QUALIFICATION  /  DRAWING DEMONSTRATION")
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(39 * mm, 174 * mm, "TOP")
    view(pdf, 41, 134, 1, orthographic([solid], lambda p: (p.X, span - p.Z)))
    dimension(pdf, (41, 134), (41, 134 + span), -10)
    pdf.drawString(39 * mm, 114 * mm, "FRONT")
    view(pdf, 41, 94, 1, orthographic(physical, lambda p: (p.X, p.Y)))
    dimension(pdf, (41, 94 - base), (41 + length, 94 - base), -10)
    dimension(pdf, (41 + length, 94 - base), (41 + length, 94), 10)
    dimension(pdf, (41 + length, 94), (41 + length, 94 + gap), 20)
    dimension(pdf, (41 + length, 94 + gap), (41 + length, 94 + gap + lid), 30)
    pdf.setFillColor(HexColor(INK))
    pdf.drawString(167 * mm, 114 * mm, "RIGHT")
    view(pdf, 168, 94, 1, orthographic(physical, lambda p: (span - p.Z, p.Y)))
    pdf.drawString(165 * mm, 169 * mm, "ISOMETRIC")
    view(pdf, 166, 119, .95, model_edges([Compound(children=physical)], (1, 1, -1), (0, 1, 0)), True)
    pdf.setFont("Helvetica", 9)
    for y, line in [(68, "1  Base coupon and cover plate shown in fixture position."),
                    (62, "2  Cover is held at the indicated gap by an omitted fixture."),
                    (56, "3  Base and cover material  6061-T6 aluminum (illustrative)."),
                    (50, "4  Nominal dimensions shown. Finish and tolerances require release.")]:
        pdf.drawString(17 * mm, y * mm, line)
    pdf.setFillColor(HexColor(INK))
    pdf.rect(9 * mm, 9 * mm, 279 * mm, 30 * mm, fill=1, stroke=0)
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(16 * mm, 28 * mm, "PROJECT 01   /   CHANNEL COUPON")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(16 * mm, 19 * mm, "ASSEMBLY    |    THIRD-ANGLE    |    MM    |    ORTHOGRAPHIC 1:1 AT A4")
    pdf.drawString(187 * mm, 28 * mm, f"{case.case_id.upper()}   /   REV 1")
    pdf.drawString(187 * mm, 19 * mm, "DEMONSTRATION ONLY    |    SHEET 1 OF 1")
    pdf.save()


def generate(case, output):
    body_bounds = {name: np.array(bounds) * 1000 for name, bounds in case.geometry.boxes().items()}
    models = {}
    records = {}
    for name, bounds in body_bounds.items():
        sizes = bounds[1] - bounds[0]
        model = Pos(*bounds[0]) * Box(*sizes, align=(Align.MIN, Align.MIN, Align.MIN))
        model.label = name
        models[name] = model
        records[name] = check(model, bounds)
    for name, parts in {"solid": ("solid",), "fluid": ("fluid",), "cover": ("cover",),
                        "assembly": ("solid", "cover"), "cht_assembly": ("solid", "fluid")}.items():
        shape = models[name] if len(parts) == 1 else Compound(label=name, children=[models[p] for p in parts])
        path = output / f"{name}.step"
        require(export_step(shape, path, unit=Unit.MM, timestamp="2026-11-26T00:00:00"), f"STEP export failed {name}")
        recovered = sorted(import_step(path).solids(), key=lambda item: item.center().Y)
        require(len(recovered) == len(parts), f"STEP solid count changed in {name}")
        records[f"{name}_step_reimport"] = {
            part: check(recovered[i], body_bounds[part]) for i, part in enumerate(parts)
        }
    drawing(output / "coupon_drawing.pdf", case, [models["solid"], models["cover"]])
    write_json(output / "cad.json", {"case_id": case.case_id, "step_length_unit": "mm", "bodies": records})
