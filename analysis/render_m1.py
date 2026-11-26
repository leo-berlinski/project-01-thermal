"""Generate the M1 Markdown report and PDF from the versioned results."""

import argparse
import csv
from html import escape
import json
import os
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("M1_REPORT_TEMPLATE.md")


def _table_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def report_template(results):
    summary = json.loads((results / "summary.json").read_text())
    grid = {row["case"]: row for row in _table_rows(results / "design_grid.csv")}
    scenarios = {row["case"]: row for row in _table_rows(results / "sensitivity.csv")}
    nominal = summary["thermal"]["20"]
    flow = summary["flow"]
    package = summary["package"]
    diagnostic = summary["flow_validation_diagnostic"]
    rise = nominal["rise_k"]
    adverse = scenarios["combined-off-design"]

    def fmt(data, name, precision=2, scale=1.0):
        return f"{float(data[name]) * scale:.{precision}f}"

    def fmt_celsius(point):
        return f'{point["source_k"] - 273.15:.2f}'

    grid_lines = []
    for identifier in ("01", "19", "27", "12", "36"):
        row = grid[f"M1-grid-{identifier}"]
        dims = fmt(row, "width_m", 0, 1000) + " × " + fmt(row, "fin_height_m", 0, 1000)
        grid_lines.append(
            f'| {identifier} | {dims}, {row["fin_count"]} | {fmt(row, "rise_20w_k")} | '
            f'{fmt(row, "core_drop_pa")} | {fmt(row, "exchanger_mass_kg", 0, 1000)} | '
            f'{fmt(row, "machining_depth_to_gap", 1)} |'
        )
    scenario_lines = []
    for identifier, label in (
        ("flow-off-design", "Flow adverse"), ("thermal-off-design", "Thermal adverse"),
        ("combined-off-design", "Combined adverse"),
    ):
        row = scenarios[identifier]
        scenario_lines.append(
            f'| {label} | {fmt(row, "core_flow_m3_s", 2, 1000)} | {fmt(row, "rise_20w_k")} | '
            f'{fmt(row, "nominal_limiting_margin_k")} |'
        )
    alternative = next(row for row in summary["fan_comparison"]
                       if row["part"].endswith("M-F00") and row["scenario"] == "nominal")
    alternative_adverse = next(row for row in summary["fan_comparison"]
                               if row["part"].endswith("M-F00") and row["scenario"] != "nominal")
    values = {
        **{f"source{power}": fmt_celsius(point) for power, point in summary["thermal"].items()},
        "adverse_source": fmt_celsius({"source_k": float(adverse["source_20w_k"])}),
        "rise20": fmt(nominal, "rise_k"), "r20": fmt(nominal, "apparent_r_k_w", 3),
        "guard20": fmt(summary["guard"]["20"], "limiting_margin_k"),
        "qtotal": fmt(flow, "total_flow_m3_s", 3, 1000), "qcore": fmt(flow, "core_flow_m3_s", 3, 1000),
        "ptotal": fmt(flow, "fan_total_pa"), "pstatic": fmt(flow, "fan_static_pa"),
        "pcore": fmt(flow, "core_drop_pa"), "pair": fmt(flow, "fan_air_power_w", 3),
        "reh": fmt(flow, "core_re", 0), "res": fmt(nominal, "modified_re", 1),
        "entr": fmt(flow, "entrance_length_estimate_m", 1, 1000),
        "package": " × ".join(fmt(package, f"package_{dim}_m", 1, 1000)
                              for dim in ("length", "width", "height")),
        "mass": fmt(package, "exchanger_mass_kg", 0, 1000),
        "cost": fmt(package, "nominal_allowance_usd", 0), "paid": fmt(package, "paid_shop_scenario_usd", 0),
        "qp": fmt(nominal, "parasitic_heat_w"), "tout": f'{nominal["core_outlet_k"] - 273.15:.2f}',
        **{f"r{label}": fmt(nominal, f"{key}_r_k_w", 3) for label, key in
           (("case", "case"), ("joint", "contact"), ("base", "base"), ("spread", "spreading"), ("core", "core"))},
        "eta": fmt(nominal, "fin_efficiency", 3), "capacity": fmt(nominal, "core_capacity_utilization", 3),
        "mode80": fmt(summary["spreading_convergence_k_w"], "80", 6),
        "mode160": fmt(summary["spreading_convergence_k_w"], "160", 6),
        "rho": fmt(summary["air"], "density_kg_m3", 3), "pr": fmt(summary["air"], "prandtl", 3),
        "papererr": fmt(summary, "literature_comparison_rms_relative", 2, 100),
        "grid_all": str(summary["counts"]["all"]), "grid_pass": str(summary["counts"]["screen_pass"]),
        "grid_table": "\n".join(grid_lines), "scenario_table": "\n".join(scenario_lines),
        "m_flow": fmt(alternative, "core_flow_m3_s", 3, 1000),
        "m_rise": fmt(alternative, "rise_20w_k"), "m_adverse": fmt(alternative_adverse, "rise_20w_k"),
        "vind_lo": f'{diagnostic["20"]["flow_scenario_m3_s"][0] * 1000:.2f}',
        "vind_hi": f'{diagnostic["20"]["flow_scenario_m3_s"][1] * 1000:.2f}',
        "tol20": fmt(diagnostic["20"], "v14_tolerance_using_nominal_rise_as_proxy_k"),
        **{f"span{power}": fmt(diagnostic[power], "span_k") for power in ("10", "20")},
        **{f"half{power}": fmt(diagnostic[power], "best_centered_half_width_plus_2k") for power in ("10", "20")},
        **{f"{key}_delta": f'{float(scenarios[case]["rise_20w_k"]) - rise:.2f}' for key, case in
           (("contact", "dry_contact_m2k_w-high"), ("case", "case_to_footprint_k_w-high"),
            ("air", "airside_factor-low"))},
    }
    for key, benchmark in (("slab", "slab_heat_w"), ("plate", "parallel_plate_drop_pa"),
                           ("rect", "rectangular_developed_drop_pa")):
        row = summary["benchmarks"][benchmark]
        values[key] = fmt(row, "prediction", 6)
        values[key + "err"] = fmt(row, "relative_error", 6, 100)
    return re.sub(r"\{\{(\w+)\}\}", lambda match: values[match[1]], TEMPLATE.read_text())


def _inline(string):
    string = escape(string, quote=False)
    string = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", string)

    def link(match):
        name, url = match.groups()
        if url.startswith("https://"):
            return f'<link href="{escape(url, quote=True)}" color="#216485">{name}</link>'
        return name

    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, string)


def write_pdf(results, source, font_dir):
    pdfmetrics.registerFont(TTFont("ProjectSans", str(font_dir / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("ProjectSans-Bold", str(font_dir / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("ProjectSans", normal="ProjectSans", bold="ProjectSans-Bold")
    ink = colors.HexColor("#142c38")
    slate = colors.HexColor("#47616d")
    blue = colors.HexColor("#216485")
    body = ParagraphStyle("Body", fontName="ProjectSans", fontSize=9.1, leading=12.7,
                          spaceAfter=6, textColor=ink)
    title = ParagraphStyle("Title", parent=body, fontName="ProjectSans-Bold", fontSize=24,
                           leading=29, spaceAfter=12)
    section = ParagraphStyle("Section", parent=body, fontName="ProjectSans-Bold", fontSize=12,
                             leading=15, spaceBefore=5, spaceAfter=5, textColor=blue)
    eyebrow = ParagraphStyle("Eyebrow", parent=body, fontName="ProjectSans-Bold", fontSize=9,
                             textColor=blue, spaceAfter=16)
    equation = ParagraphStyle("Equation", parent=body, fontSize=9, leftIndent=12,
                               spaceAfter=2, leading=13, textColor=blue)
    small = ParagraphStyle("Small", parent=body, fontSize=8.2, leading=11.2, spaceAfter=5)
    table_cell = ParagraphStyle("Table", parent=small, spaceAfter=0)
    caption = ParagraphStyle("Caption", parent=small, textColor=slate, spaceAfter=11)
    references = ParagraphStyle("Reference", parent=small, spaceAfter=5)

    def footer(canvas, doc):
        w, _ = letter
        canvas.setStrokeColor(colors.HexColor("#abbdc5"))
        canvas.line(52, 43, w - 52, 43)
        canvas.setFont("ProjectSans", 8)
        canvas.setFillColor(slate)
        canvas.drawString(52, 29, "PROJECT 01  /  ANALYTICAL ENGINEERING")
        canvas.drawRightString(w - 52, 29, f"M1   •   {doc.page:02}")

    def format_table(lines):
        cells = [line.strip("|").split("|") for line in lines if not line.startswith("| ---")]
        data = []
        for index, row in enumerate(cells):
            data.append([
                Paragraph(("<b>" + _inline(value.strip()) + "</b>") if index == 0 else _inline(value.strip()),
                          table_cell)
                for value in row
            ])
        widths = {2: [220, 276], 4: [175, 107, 107, 107], 6: [70, 120, 86, 72, 75, 73]}
        table = Table(data, colWidths=widths[len(data[0])], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d6e6ed")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f6f8")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return table

    story = []
    for page, content in enumerate(source.split("\n--- PAGE ---\n")):
        if page:
            story.append(PageBreak())
        pending_table = []
        for line in content.splitlines() + [""]:
            if line.startswith("|"):
                pending_table.append(line)
                continue
            if pending_table:
                story.extend([format_table(pending_table), Spacer(1, 9)])
                pending_table.clear()
            if not line:
                continue
            if line.startswith("# "):
                story.append(Paragraph(_inline(line[2:]), title))
            elif line.startswith("## "):
                story.append(Paragraph(_inline(line[3:]), section))
            elif line.startswith("PROJECT 01"):
                story.append(Paragraph(_inline(line), eyebrow))
            elif line.startswith("EQUATION "):
                story.append(Paragraph(_inline(line[9:]), equation))
            elif line.startswith("FIGURE "):
                plot = Image(str(results / line[7:]))
                max_height = 172 if line[7:] == "design_trade_space.png" else 192
                scale = min(450 / plot.imageWidth, max_height / plot.imageHeight)
                plot.drawWidth, plot.drawHeight = plot.imageWidth * scale, plot.imageHeight * scale
            elif line.startswith("CAPTION "):
                story.append(KeepTogether([plot, Paragraph(_inline(line[8:]), caption)]))
            elif line.startswith("- "):
                story.append(Paragraph(_inline(line[2:]), body, bulletText="•"))
            else:
                style = references if re.match(r"\[\d", line) else body
                story.append(Paragraph(_inline(line), style))
    document = SimpleDocTemplate(
        str(results / "M1_report.pdf"), pagesize=letter,
        rightMargin=52, leftMargin=52, topMargin=42, bottomMargin=55,
        title="First-principles engineering of a ducted cooling module",
        author="Project 01 engineering", invariant=True,
    )
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1795694400")  # 2026-11-26 12:00 UTC.
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results" / "m1")
    parser.add_argument("--font-dir", type=Path, default=ROOT / ".venv" / "lib" / "python3.12"
                        / "site-packages" / "matplotlib" / "mpl-data" / "fonts" / "ttf")
    args = parser.parse_args()
    source = report_template(args.results)
    markdown = re.sub(r"^FIGURE (.+)$", r"![Engineering plot](\1)", source, flags=re.M)
    markdown = re.sub(r"^(EQUATION|CAPTION) (.+)$", r"> \2", markdown, flags=re.M)
    markdown = markdown.replace("--- PAGE ---", "---")
    (args.results / "M1_report.md").write_text(markdown)
    write_pdf(args.results, source, args.font_dir)


if __name__ == "__main__":
    main()
