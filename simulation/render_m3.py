"""Render the M3 technical report from retained analysis and CAD files."""
import csv
import json
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/m3"
NAVY = HexColor("#18364a")
TEAL = HexColor("#007b81")
MUTED = HexColor("#466275")
PALE = HexColor("#e7f2f3")
PALE_GRAY = HexColor("#f2f6f8")
WIDTH, HEIGHT = letter
LEFT, RIGHT = 48, 564


def load(path):
    return json.loads(path.read_bytes())


def paragraph(pdf, content, x, y, width=RIGHT - LEFT, size=10.3, leading=14.6, color=NAVY):
    style = ParagraphStyle("Body", fontName="Helvetica", textColor=color, fontSize=size, leading=leading)
    block = Paragraph(content, style)
    _, h = block.wrap(width, HEIGHT)
    block.drawOn(pdf, x, y - h)
    return y - h


def section(pdf, y, heading, prose, width=RIGHT - LEFT):
    pdf.setFillColor(TEAL)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(LEFT, y, heading)
    return paragraph(pdf, prose, LEFT, y - 8, width) - 20


def picture(pdf, filename, y, height, width=RIGHT - LEFT):
    art = ImageReader(str(DATA / filename))
    iw, ih = art.getSize()
    ratio = min(width / iw, height / ih)
    pdf.drawImage(art, LEFT + (width - iw * ratio) / 2, y - ih * ratio, iw * ratio, ih * ratio, mask="auto")
    return y - ih * ratio


def heading(pdf, page, title, kicker):
    pdf.setFillColor(TEAL)
    pdf.rect(LEFT, 748, 33, 3, fill=1, stroke=0)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(LEFT + 45, 745, f"PROJECT 01   /   M3   /   {kicker.upper()}")
    paragraph(pdf, title, LEFT, 726, size=32, leading=36)
    pdf.setStrokeColor(PALE)
    pdf.line(LEFT, 39, RIGHT, 39)
    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(MUTED)
    pdf.drawString(LEFT, 25, "COOLING MODULE   /   0.3 PRELIMINARY ENGINEERING")
    pdf.drawRightString(RIGHT, 25, f"{page:02}   /   08")


def table(pdf, y, rows, widths, size=9):
    for j, row in enumerate(rows):
        height = max(25, 14 + max(Paragraph(str(c), ParagraphStyle("Cell", fontName="Helvetica",
                     fontSize=size, leading=12)).wrap(w - 14, 100)[1] for c, w in zip(row, widths, strict=True)))
        pdf.setFillColor(NAVY if j == 0 else (PALE_GRAY if j % 2 else white))
        pdf.rect(LEFT, y - height, sum(widths), height, fill=1, stroke=0)
        x = LEFT
        for cell, width in zip(row, widths, strict=True):
            value = f"<b>{cell}</b>" if j == 0 else str(cell)
            paragraph(pdf, value, x + 7, y - 7, width - 14, size, 12, white if j == 0 else NAVY)
            x += width
        y -= height
    return y - 19


def write_bom():
    configs = ROOT / "simulation/m3/configs"
    catalog = load(configs / "catalog_v1.json")
    common = load(configs / "common_bom_v1.json")
    rows = []
    sources = {
        "skived-axial": (
            "https://www.digikey.com/en/products/detail/wakefield-thermal-solutions/SKV606021-AL/10108372",
            "https://www.digikey.com/en/products/detail/delta-electronics/AFB0612SH-AF00/1014365"),
        "extrusion-blower": (
            "https://www.heatsinkusa.com/3-500-wide-extruded-aluminum-heatsink/",
            "https://www.digikey.com/en/products/detail/delta-product-groups/BFB0512HH-F00/1014446"),
    }
    for family, profile in catalog.items():
        fan_path = (configs / profile["fan"] if family == "skived-axial"
                    else ROOT / "analysis/configs" / profile["fan"])
        fan = load(fan_path)
        sink_link, fan_link = sources[family]
        design_rows = [(profile["sink"], profile["sink_cost_usd"], sink_link),
                       (fan["part"], profile["fan_cost_usd"], fan_link)]
        design_rows.extend((line["item"], line["usd"], line["basis"]) for line in common)
        rows.extend((family, item, f"{cost:.2f}", basis) for item, cost, basis in design_rows)
        rows.append((family, "Forecast total", f"{sum(x[1] for x in design_rows):.2f}",
                     "Conditional on existing equipment, metrology and free shop access"))
    with (DATA / "costed_bom.csv").open("w") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(("configuration", "item_for_single_unit", "forecast_usd", "basis"))
        writer.writerows(rows)


def render():
    write_bom()
    selected = load(DATA / "selected/analysis/case_results.json")
    reference = load(DATA / "reference/analysis/case_results.json")
    variant = load(DATA / "variant/analysis/case_results.json")
    dims = load(DATA / "selected/cad/cad.json")["envelope_mm"]
    rank = load(DATA / "ranking.json")
    actual = next(row for row in rank["ranking"] if row["id"] == "skived-axial-60-22-0.6")
    nominal = selected["numerical_case_c"]
    power = selected["analysis"]["fan_upper_catalog_electric_w"]
    flow = selected["analysis"]["flow"]
    adverse = selected["stress_scenarios"]["combined adverse"]
    ref_flow = reference["analysis"]["flow"]
    pdf = canvas.Canvas(str(DATA / "M3_report.pdf"), pagesize=letter, invariant=True)
    pdf.setTitle("Project 01 M3 | A 20 W benchtop cooling module")
    pdf.setAuthor("Project 01 Engineering")

    heading(pdf, 1, "A 20 W benchtop<br/>cooling module", "Design selection")
    paragraph(pdf, "Advance the stock Wakefield skived heatsink and Delta axial fan to M4 detailed engineering.",
              LEFT, 628, size=16, leading=21)
    picture(pdf, Path("selected/cad/isometric.png"), 573, 290)
    cards = ((f"{nominal['20']:.2f} °C", "Case at 20 W, 30 °C inlet"),
             (f"{flow['core_flow_m3_s']*1000:.2f} L/s", "Estimated through-fin flow"),
             (f"${actual['cost_usd']:.2f}", "Forecast incl. contingency"))
    for i, (value, label) in enumerate(cards):
        x = LEFT + i * 174
        pdf.setFillColor(PALE)
        pdf.roundRect(x, 211, 165, 58, 5, fill=1, stroke=0)
        paragraph(pdf, value, x + 10, 255, 145, 20, 22)
        paragraph(pdf, label, x + 10, 229, 145, 8.4, 10, MUTED)
    section(pdf, 176, "Selection and release status",
            f"Nominal thermal estimates clear the 70 °C and 2.00 K/W limits at the 20 W design point. The assembled "
            f"CAD envelope is {dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f} mm. The combined adverse numerical case "
            f"reaches {adverse['fine_case_22_c']:.2f} °C at 22 W. Installed flow, contact resistance, guard access, "
            "mount detail and independent thermal protection remain M4 release items. All thermal and airflow values in this report are predictions.")
    pdf.showPage()

    heading(pdf, 2, "Trade space", "Geometry and supply")
    y = paragraph(pdf, f"The deterministic sweep evaluated {rank['screened']} configurations. {rank['eligible']} clear the "
                  "nominal thermal, dimensional, catalog power, preliminary cost and CAD-clearance screens. "
                  "The selected 0.60 mm tip gap gives more assembly tolerance than 0.30 mm for a negligible predicted temperature difference.",
                  LEFT, 668) - 22
    y = table(pdf, y, [
        ("Quantity", "Wide extrusion reference", "Selected skived axial"),
        ("Core / fan", "HeatSinkUSA 3.5 / Delta BFB0512HH", "Wakefield SKV606021-AL / Delta AFB0612SH"),
        ("Case, FV 20 / 22 W", f"{reference['numerical_case_c']['20']:.2f} / {reference['numerical_case_c']['22']:.2f} °C",
         f"{nominal['20']:.2f} / {nominal['22']:.2f} °C"),
        ("Core flow / pressure", f"{ref_flow['core_flow_m3_s']*1000:.2f} L/s / {ref_flow['core_drop_pa']:.1f} Pa",
         f"{flow['core_flow_m3_s']*1000:.2f} L/s / {flow['core_drop_pa']:.1f} Pa"),
        ("Core plus fan mass", "≈155 g proxy with effective fin shape", f"≈{actual['mass_sink_fan_g']:.0f} g proxy"),
        ("Fan rated / upper", "2.52 / 3.84 W", f"3.24 / {power:.2f} W"),
        ("Single-build forecast", "$131.64", f"${actual['cost_usd']:.2f}"),
    ], (135, 190, 191))
    y = picture(pdf, Path("trade_space.png"), y + 1, 208) - 12
    paragraph(pdf, "Dashed line marks the 70 °C stress comparison. The dotted line includes the X allowance. "
              "The axial 18 mm transition clashed with a terminal boot. The 25 mm transition exceeds the operating length allowance. "
              "At 22 mm, the 0.90 mm tip-gap variant regenerates and passes the nominal numerical checks.",
              LEFT, y, size=9.5, leading=13)
    pdf.showPage()

    heading(pdf, 3, "Models at decision scale", "Analytical and numerical")
    y = section(pdf, 656, "Pressure and flow split",
                "Balance the density-scaled, digitized static fan curve with the system. Evaluate parallel core, tip and side paths "
                "at common pressure. Sum developed rectangular friction, the combined-entry asymptote and local losses. Convert Fanning "
                "wall friction through hydraulic diameter. Use face velocity for the exit and grille allowance and fan outlet velocity for "
                "the expansion term. The fan curve is empirical. Installed local losses and leakage are engineering estimates.")
    y = section(pdf, y, "Analytical heat paths",
                "Sum case-to-footprint, interface, uniform base, spreading and core resistances. Screen the dense plate fin using "
                "Teertstra’s inlet-referenced conductance with a fin-efficiency correction. The wider profile uses the mean rectangular "
                "uniform-wall bulk coefficient of Muzychka and Yovanovich on its fin sides. That all-wall-to-two-side mapping is approximate. "
                f"Even the optimistic wide case including floor area, an isothermal base and 30% higher coefficient predicts "
                f"{reference['analysis']['optimistic_floor_case_20_c']:.1f} °C at 20 W.")
    y = section(pdf, y, "Conjugate solid and air energy balances",
                "Solve steady three-dimensional finite-volume conduction with uniform heat input over a 40 × 20 mm patch. "
                "The fin side resistance combines half-cell conduction and bulk air film. Each channel advects sensible heat axially. "
                "Convert the inlet-referenced plate-fin coefficient to a film through the isothermal effectiveness relation. "
                "Skip upper-tip and base-floor convection and set external heat leaks to zero. Add the interface and case rise after solid solution.")
    y = picture(pdf, Path("selected/analysis/thermal_fields.png"), y + 3, 190) - 9
    paragraph(pdf, "Selected fine-grid fields at 20 W. Color scales are panel-specific. The air panel represents bulk channel "
              "temperature. Its flow distribution is supplied by the hydraulic model and scenarios.", LEFT, y, size=9, leading=12)
    pdf.showPage()

    heading(pdf, 4, "Numerical verification", "References and refinement")
    y = paragraph(pdf, "Benchmark the implemented conduction and advection operators against physical exact solutions. "
                  "Use a Fourier-series developed rectangular solution to verify the core friction polynomial separately. "
                  "The mesh convergence test governs heat transfer. Installed pressure closure and model-form ranges have separate evidence.",
                  LEFT, 667) - 18
    y = table(pdf, y, [
        ("Benchmark", "Maximum relative error", "Limit"),
        ("Uniform-flux / Robin slab", f"{selected['benchmarks']['slab']['relative_error']:.2e}", "2%"),
        ("Isothermal plug flow", f"{100 * selected['benchmarks']['plug']['relative_error']:.3f}%", "2%"),
        ("Developed duct pressure", f"{100 * max(x['relative_error'] for x in selected['benchmarks']['friction'].values()):.3f}%", "2%"),
    ], (238, 164, 114))
    rows = [("Case", "Coarse / medium / fine rise (K)", "Fine-pair change", "Fine grid")]
    for label, run in (("Selected", selected), ("Reference", reference), ("Gap variant", variant)):
        rows.append((label, " / ".join(f"{v['heater_case_rise_k']:.4f}" for v in run["levels"]),
                     f"{100 * run['convergence']['fine_pair_relative_change']:.3f}%",
                     f"{run['levels'][-1]['solid_cells'] + run['levels'][-1]['fluid_cells']:,}"))
    y = table(pdf, y, rows, (114, 205, 103, 94))
    y = picture(pdf, Path("selected/analysis/convergence.png"), y + 5, 164) - 4
    peak = max(row["relative_energy_defect"] for run in (selected, reference, variant) for row in run["levels"])
    paragraph(pdf, f"Maximum relative integrated energy defect {peak:.2e}. Three nested grids refine every nominal material "
              "interval. Independent exact-exponential channel integration reproduced the nominal rise to within 0.04 K "
              "and agreed on the adverse excursion. These checks verify the equations and code. Bench measurements establish physical performance.",
              LEFT, y, size=9.3, leading=13)
    pdf.showPage()

    heading(pdf, 5, "Mechanical assembly", "Drawings and fabrication")
    y = picture(pdf, Path("selected/cad/exploded.png"), 665, 300) - 12
    y = section(pdf, y, "Stock parts and simple fabrication",
                "Use a stocked 60 × 60 × 21 mm skived core and 60 mm axial frame. Fit a removable transition, U-section shroud "
                "and compliant side seals to measured stock. Source or cut the captured 4 mm-aperture grilles from suitable rigid sheet mesh. "
                "Cut and bend the terminal shield and support ledges, and use two spring straps on the underside heater. "
                "The core goes into the frame stock, with no fin-slot cutting. Maintain positive retention independently of the fin tips.")
    section(pdf, y, "Preliminary drawing and contact controls",
            "The two-sheet A3 drawing gives the assembly envelope, datums, plan, side and end views, enlarged core, and "
            "preliminary mechanical interfaces. The CAD provides separate parts and a round-tripped STEP assembly. "
            "The supplier STEP was unavailable through the project download path. Check the drawing-based proxy against source CAD or measured stock. "
            "Resolve capture and fastener engagement, loaded clearance, terminal boots and probe-access tests in M4.")
    pdf.showPage()

    heading(pdf, 6, "Robustness and bench evidence", "Commissioning")
    y = picture(pdf, Path("selected/analysis/sensitivity.png"), 668, 238) - 12
    y = section(pdf, y, "Combined off-design condition",
                f"With lower installed fan curve, coarse seal tolerance, high contact resistance, degraded air-side transfer and a starved "
                f"channel center, the finite-volume case is {adverse['fine_case_22_c']:.2f} °C at "
                f"{adverse['core_l_s']:.2f} L/s at 22 W. The same assumptions need approximately "
                f"{selected['combined_adverse_minimum_core_l_s_for_70_c']:.2f} L/s to reach 70 °C. "
                "In a preliminary bench screen, use at least 2.25 L/s lower-bounded through-core flow and at most 0.65 K/W upper-bounded "
                "case-plus-joint resistance. These targets support commissioning, and M6 retains the approved acceptance criteria.")
    y = section(pdf, y, "Independent observables",
                "At fixed fan voltage with heater isolated, measure low-load flow with a calibrated instrument or a characterized low-head "
                "displacement capture. Use pressure taps and a grouped exhaust traverse to bound bypass and center starvation. "
                "Across controlled heater remounts, measure case and base separately at a commissioning load. Bound spreading and "
                "parasitic heat before estimating contact. Freeze these bounds before the two held-out thermal points.")
    paragraph(pdf, "A bulk model supports sizing and ranking. It leaves three-dimensional separated flow, guard drag, remount scatter and cutoff "
              "lag as measurements. Introduce a more detailed model only if those observations leave a consequential design choice unresolved.",
              LEFT, y, size=9.4, leading=13.2)
    pdf.showPage()

    heading(pdf, 7, "Power, protection and cost", "Bench architecture")
    y = section(pdf, 657, "Independent DC branches",
                "A fused 12 V fan branch stays at constant setting. A separate adjustable current-limited DC heater branch "
                "powers the Ohmite 6.8 Ω chassis heater. The design uses a DC-rated manual heater disconnect and independent "
                "thermostat-controlled power interruption with hardware re-arm. Guard heater terminals and airflow openings. "
                "Temperature logging, tach and software remain electrically independent of the protective function.")
    y = table(pdf, y, [
        ("Selected cost line", "USD", "Basis"),
        ("Stock sink and axial fan", "$29.86", "US distributor snapshots"),
        ("Heater, thermostat, relay", "$19.86", "US distributor snapshots"),
        ("Wiring, switchgear, duct, guards and fittings", "$26.00", "Allowances, free shop access"),
        ("Interface, probes and fixture supplies", "$23.00", "Assumes existing meters and reference"),
        ("Freight, tax and contingency", "$40.00", "Includes $18 contingency"),
        ("Total", f"${actual['cost_usd']:.2f}", "$11.28 to the cap"),
    ], (253, 72, 191))
    y = section(pdf, y, "Hardware release checks",
                "Confirm the thermostat’s DC interrupt topology, anti-repeat reset, relay fault disposition, independent cutoff mount, "
                "lead insulation and accessible disconnect. Observe actual power removal and hottest case peak with separate instruments "
                "and software inactive during a director-authorized commissioning test. A 70 ±5 °C nominal cutoff leaves only 5 K "
                "from its upper catalog tolerance to the proposed 80 °C protected source limit.")
    paragraph(pdf, "The forecast assumes suitable current-limited sources and metrology on hand or borrowed. A $25 shop charge "
              "raises the forecast to $163.72. The landed basket and actual access govern purchase authorization.", LEFT, y)
    pdf.showPage()

    heading(pdf, 8, "Reproduction and release", "Evidence index")
    y = section(pdf, 660, "Reproduce the engineering package",
                "Use the pinned uv-created M2 environment, one numerical thread, the versioned M3 inputs and the retained run manifests. "
                "The CLI screens all candidates, exports and checks CAD, stores three mesh levels, solves and plots. "
                "Nominal, reference and changed-input runs have independent stage outputs and hashes. Recovery checks retain invalid "
                "geometry rejection, process-group timeout and verified replay.")
    y = table(pdf, y, [
        ("Task", "Command from the project root"),
        ("Screen candidates", ".venv-m2/bin/python -m simulation.m3 screen results/m3"),
        ("Generate one M3 case", ".venv-m2/bin/python -m simulation.m3 run CONFIG OUTPUT"),
        ("Rebuild this PDF", ".venv-m2/bin/python -m simulation.render_m3"),
    ], (151, 365))
    y = section(pdf, y, "Technical reference points",
                "[1] Teertstra, Yovanovich and Culham, <i>Analytical Forced Convection Modeling of Plate Fin Heat Sinks</i>, "
                "<link href='https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf' color='#007b81'>author PDF</link>.<br/>"
                "[2] Muzychka and Yovanovich, <i>Laminar Forced Convection Heat Transfer in the Combined Entry Region of Non-Circular Ducts</i>, "
                "<link href='https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl04-22.pdf' color='#007b81'>ASME author PDF</link>.<br/>"
                "[3] Muzychka and Yovanovich, <i>Pressure Drop in Laminar Developing Flow in Noncircular Ducts</i>, 2009. "
                "The researcher report gives the pressure normalization, supplier sources, fan digitization and metrology references.")
    y = section(pdf, y, "The M4 release gate",
                "Confirm supplier geometry and stock, the mechanical capture details, clearances and electrical ratings. "
                "Close the physical budget with actual access and costs. Plan and obtain approval for fabrication and bench commissioning, "
                "then freeze separately measured or bounded model inputs for the 10 W and 20 W validations. The independent verification "
                "report and decision log record the retained defects, corrections and release holds.")
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    render()
