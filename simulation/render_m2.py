"""Generate the M2 technical report from retained production evidence."""
import argparse
from html import escape
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("M2_REPORT_TEMPLATE.md")
INK, TEAL, SLATE = (colors.HexColor(color) for color in ("#17354a", "#087c83", "#4a6573"))


def read(path):
    return json.loads(path.read_bytes())


def report_text(results):
    rows = []
    all_levels = []
    data = {}
    for label, prefix, q1 in (("nominal", "n", 18.183544206), ("variant", "v", 19.550158062)):
        case_dir = results / label
        summary = read(case_dir / "benchmarks.json")
        manifest = read(case_dir / "manifest.json")
        levels = summary["levels"]
        all_levels.extend(levels)
        fine = levels[-1]
        for row, name in zip(levels, ("Coarse", "Medium", "Fine")):
            rows.append(f"| {label.capitalize()} / {name} | {row['mesh']['cells']:,} | "
                        f"{row['flow']['pressure_drop_pa'] * 1000:.6f} | "
                        f"{row['cht']['source_area_mean_rise_k']:.6f} |")
        source = summary["convergence"]["source_area_mean_rise_k"]
        pressure = summary["convergence"]["pressure_drop_pa"]
        rss = max(a["peak_sampled_aggregate_rss_bytes"] for a in manifest["attempts"]) / 1024**2
        elapsed = sum(a["wall_seconds"] for a in manifest["attempts"])
        storage = sum(p.stat().st_size for p in case_dir.rglob("*") if p.is_file()) / 1024**2
        cht = fine["cht"]
        metrics = {
            "slab": f"{fine['slab']['hot_heat_w']:.2f}",
            "pressure": f"{fine['flow']['pressure_drop_pa'] * 1000:.6f}",
            "pressure_error": f"{fine['flow']['pressure_loss_error'] * 100:.4f}",
            "source": f"{cht['source_area_mean_rise_k']:.6f}", "cells": f"{fine['mesh']['cells']:,}",
            "heater": f"{cht['heater_w']:.5f}" + " / " + f"{cht['outlet_advected_sensible_enthalpy_w']:.5f}",
            "balance": f"{max(row['cht']['energy_relative_error'] for row in levels):.2e}",
            "interface": f"{max(row['cht']['interface_flux_relative_error'] for row in levels):.2e}",
            "source_change": f"{source['fine_pair_relative_change'] * 100:.5f}",
            "pressure_change": f"{pressure['fine_pair_relative_change'] * 100:.4f}",
            "gci": f"{source['gci_fine'] * 100:.5f} / {pressure['gci_fine'] * 100:.4f}",
            "q1_error": f"{abs(cht['source_area_mean_rise_k'] - q1):.6f}",
            "outlet": f"{cht['outlet_bulk_rise_k']:.6f}",
            "order": f"{source['observed_order']:.3f} and {pressure['observed_order']:.3f}",
            "rss": f"{rss:.0f}", "elapsed": f"{elapsed:.2f}", "storage": f"{storage:.2f}",
        }
        data.update({f"{prefix}_{name}": value for name, value in metrics.items()})
    data.update(
        level_rows="\n".join(rows),
        jacobian=f"{min(row['mesh']['min_scaled_jacobian'] for row in all_levels):.8f}",
        pe=f"{max(row['cht']['max_streamwise_cell_peclet'] for row in all_levels):.3f}",
        slab_error=f"{max(row['slab']['heat_rate_relative_error'] for row in all_levels):.2e}",
        slab_temp_error=f"{max(row['slab']['max_temperature_error_over_delta'] for row in all_levels):.2e}",
        pressure_error=f"{100 * max(row['flow']['pressure_loss_error'] for row in all_levels):.4f}",
        profile_error=f"{100 * max(row['flow']['velocity_relative_l2'] for row in all_levels):.4f}",
    )
    return re.sub(r"\{\{(\w+)\}\}", lambda match: data[match[1]], TEMPLATE.read_text())


def inline(value):
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(value, quote=False))
    return re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)", r'<link href="\2" color="#087c83">\1</link>', value)


def raster_drawing(results, scratch):
    """Render the actual output drawing for its reduced-scale report illustration."""
    fontconfig = scratch / "fontconfig.xml"
    fontconfig.write_text(f'''<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>/System/Library/Fonts</dir>
  <dir>/Library/Fonts</dir>
  <cachedir>{escape(str(scratch / "fonts"))}</cachedir>
  <alias><family>Helvetica</family><prefer><family>Arial</family></prefer></alias>
</fontconfig>
''')
    target = scratch / "drawing-example"
    subprocess.run(["pdftoppm", "-png", "-r", "160", "-singlefile",
                    str(results / "nominal" / "coupon_drawing.pdf"), str(target)],
                   env={**os.environ, "FONTCONFIG_FILE": str(fontconfig)}, check=True, timeout=30)
    return target.with_suffix(".png")


def render(results, content, drawing):
    fonts = distribution("matplotlib").locate_file("matplotlib/mpl-data/fonts/ttf")
    for name, suffix in (("M2Sans", ""), ("M2SansBold", "-Bold")):
        pdfmetrics.registerFont(TTFont(name, str(fonts / f"DejaVuSans{suffix}.ttf")))
    pdfmetrics.registerFontFamily("M2Sans", normal="M2Sans", bold="M2SansBold")
    body = ParagraphStyle("Body", fontName="M2Sans", fontSize=9.4, leading=13.4, spaceAfter=8, textColor=INK)
    title = ParagraphStyle("Title", parent=body, fontName="M2SansBold", fontSize=28, leading=32, spaceAfter=15)
    eyebrow = ParagraphStyle("Eyebrow", parent=body, fontName="M2SansBold", fontSize=8.6, textColor=TEAL, spaceAfter=13)
    heading = ParagraphStyle("Heading", parent=body, fontName="M2SansBold", fontSize=12.5,
                             leading=15.5, textColor=TEAL, spaceBefore=4, spaceAfter=6)
    small = ParagraphStyle("Small", parent=body, fontSize=8.25, leading=11.3, spaceAfter=0)
    caption = ParagraphStyle("Caption", parent=small, textColor=SLATE, spaceAfter=9, spaceBefore=3)
    command = ParagraphStyle("Command", parent=small, fontName="Courier", fontSize=7.0,
                             spaceAfter=5, leftIndent=9, textColor=TEAL)
    story = []

    def put_table(lines):
        data = [[part.strip() for part in line.strip("|").split("|")]
                for line in lines if not line.startswith("| ---")]
        widths = {2: (152, 346), 3: (257, 120, 121), 4: (213, 95, 95, 95)}[len(data[0])]
        cells = [[Paragraph(f"<b>{inline(item)}</b>" if idx == 0 else inline(item), small)
                  for item in row] for idx, row in enumerate(data)]
        table = Table(cells, hAlign="LEFT", colWidths=widths)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d7e9eb")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f6f7")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.extend((table, Spacer(1, 11)))

    for number, page in enumerate(content.split("\n--- PAGE ---\n"), 1):
        if number > 1:
            story.append(PageBreak())
        pending = []
        for line in page.splitlines() + [""]:
            if line.startswith("|"):
                pending.append(line)
                continue
            if pending:
                put_table(pending)
                pending.clear()
            if line.startswith("# "):
                story.append(Paragraph(inline(line[2:]), title))
            elif line.startswith("## "):
                story.append(Paragraph(inline(line[3:]), heading))
            elif line.startswith("PROJECT 01"):
                story.append(Paragraph(inline(line), eyebrow))
            elif line.startswith("FIGURE "):
                _, height, path = line.split()
                plot = Image(str(drawing if path == "drawing-example.png" else results / path))
                factor = min(483 / plot.imageWidth, int(height) / plot.imageHeight)
                plot.drawWidth, plot.drawHeight = plot.imageWidth * factor, plot.imageHeight * factor
            elif line.startswith("CAPTION "):
                story.append(KeepTogether([plot, Paragraph(inline(line[8:]), caption)]))
            elif line.startswith("COMMAND "):
                story.append(Paragraph(inline(line[8:]), command))
            elif line:
                story.append(Paragraph(inline(line), body))

    def footer(pdf, document):
        pdf.setFillColor(TEAL)
        pdf.rect(51, 750, 36, 3, fill=1, stroke=0)
        pdf.setStrokeColor(colors.HexColor("#bdd5d9"))
        pdf.line(51, 40, 561, 40)
        pdf.setFillColor(SLATE)
        pdf.setFont("M2Sans", 8)
        pdf.drawString(51, 25, "PROJECT 01  /  CAD AND NUMERICAL VERIFICATION")
        pdf.drawRightString(561, 25, f"M2   /   {document.page:02}")

    document = SimpleDocTemplate(str(results / "M2_report.pdf"), pagesize=letter, title=
                                  "From solid models to verified heat transfer", author="Project 01 Engineering",
                                  invariant=True, leftMargin=51, rightMargin=51, topMargin=52, bottomMargin=51)
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results" / "m2")
    args = parser.parse_args()
    results = args.results.resolve()
    if not results.is_relative_to(ROOT):
        parser.error("Results must stay in the project repository")
    check = ROOT / ".m2-work"
    check.mkdir(exist_ok=True)
    content = report_text(results)
    with TemporaryDirectory(dir=check) as folder:
        render(results, content, raster_drawing(results, Path(folder)))
    markdown = re.sub(r"^FIGURE \d+ (.+)$", lambda m: (
        "[Generated vector drawing](nominal/coupon_drawing.pdf)" if m[1] == "drawing-example.png"
        else f"![Generated engineering figure]({m[1]})"), content, flags=re.M)
    markdown = re.sub(r"^CAPTION ", "> ", markdown, flags=re.M)
    markdown = re.sub(r"^COMMAND (.+)$", r"`\1`", markdown, flags=re.M)
    (results / "M2_report.md").write_text(markdown.replace("--- PAGE ---", "---"))


if __name__ == "__main__":
    main()
