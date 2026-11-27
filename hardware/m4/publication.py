"""Authoring source for the M4 report and the separate illustrated build manual."""
import csv
from decimal import Decimal
from html import escape
import json
import shutil
import sys
from pathlib import Path

from build123d import import_step
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from cad.m4.drawing import output_quick_illustration
from cad.m4.model import Part
from hardware.m4.bench import export_bench
from hardware.m4.schematic import render as electrical
from cad.m4.__main__ import supervise_m4
from simulation.m2.__main__ import GIB, compute_lock, run_path, runtime_env
from simulation.m2.common import digest, require, write_json

ROOT = Path(__file__).resolve().parents[2]
INK = HexColor("#172f43")
GRAY = HexColor("#485e6f")
TEAL = HexColor("#006e75")
FAINT = HexColor("#e8f1f2")
PALE = HexColor("#f5f7f8")
LEFT, RIGHT = 47, 565


def text(pdf, x, y, content, size=10, bold=False, color=INK):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.drawString(x, y, content)


def paragraph(pdf, y, content, *, x=LEFT, width=RIGHT-LEFT, size=10.3, leading=15, color=INK):
    style = ParagraphStyle("m4", fontName="Helvetica", fontSize=size, leading=leading, textColor=color)
    block = Paragraph(escape(content), style)
    _, height = block.wrap(width, 700)
    if y-height < 41:
        raise ValueError(f"Publication page overflow for {content[:70]}")
    block.drawOn(pdf, x, y-height)
    return y-height-7


def page(pdf, index, count, title, subtitle, track):
    pdf.setFillColor(TEAL)
    pdf.rect(LEFT, 750, 33, 3, fill=1, stroke=0)
    text(pdf, LEFT+43, 747, f"PROJECT 01   /   {track.upper()}", 9, True, TEAL)
    text(pdf, LEFT, 704, title, 31, True)
    paragraph(pdf, 687, subtitle, size=11, leading=16, color=GRAY)
    pdf.setStrokeColor(FAINT)
    pdf.line(LEFT, 39, RIGHT, 39)
    text(pdf, LEFT, 24, "THERMAL MANAGEMENT MODULE  /  REV A  /  M4C PROVISIONAL", 8, True, GRAY)
    text(pdf, RIGHT-34, 24, f"{index:02d} / {count:02d}", 8, color=GRAY)
    return 648


def section(pdf, y, topic, content):
    text(pdf, LEFT, y, topic, 13, True, TEAL)
    return paragraph(pdf, y-10, content)-14


def table(pdf, y, heading, rows, widths):
    for i, row in enumerate((heading, *rows)):
        styles = [ParagraphStyle("cell", fontName="Helvetica-Bold" if i==0 else "Helvetica",
                                 fontSize=9.2, leading=12.2, textColor=white if i==0 else INK)
                  for _ in row]
        blocks = [Paragraph(escape(str(c)), style) for c, style in zip(row, styles, strict=True)]
        heights = [p.wrap(w-15, 700)[1] for p,w in zip(blocks,widths, strict=True)]
        total = max(heights)+16
        if y-total < 41:
            raise ValueError("Publication table overflow")
        pdf.setFillColor(INK if i==0 else FAINT if i%2 else PALE)
        pdf.rect(LEFT,y-total,sum(widths),total,fill=1,stroke=0)
        x=LEFT
        for b,w,h in zip(blocks,widths,heights,strict=True):
            b.drawOn(pdf,x+7,y-h-8)
            x+=w
        y -= total
    return y-20


def note(pdf, y, title, prose):
    pdf.setFillColor(FAINT)
    pdf.roundRect(LEFT,y-77,RIGHT-LEFT,77,7,fill=1,stroke=0)
    text(pdf,LEFT+13,y-18,title,11,True,TEAL)
    paragraph(pdf,y-25,prose,x=LEFT+13,width=RIGHT-LEFT-26,size=9.6,leading=13)
    return y-93


def art(pdf, production, record, ids, *, kind, y, height):
    parts = [Part(id, record["parts"][id]["name"], import_step(production/"step"/f"{id}.step"),
                  record["parts"][id]["category"], record["parts"][id]["material"]) for id in ids]
    output_quick_illustration(pdf, parts, (LEFT+12)/2.8346, (y-height)/2.8346, (RIGHT-LEFT-24)/2.8346,
                              height/2.8346, kind)
    return y-height-20


def read_bom():
    totals = {}
    with (ROOT/"hardware/m4/bom.csv").open(newline="") as stream:
        for item in csv.DictReader(stream):
            group = item["group"]
            totals[group] = totals.get(group, Decimal("0")) + Decimal(item["quantity"])*Decimal(item["unit_usd"])
    return totals, sum(totals.values())


def technical(output, production, record, thermo):
    pdf = Canvas(str(output/"M4_technical_report.pdf"), pagesize=letter, invariant=True)
    pdf.setAuthor("Project 01 Engineering")
    pdf.setTitle("Project 01 | M4 Rev A detailed engineering")
    counts = len([id for id in record["parts"] if id.startswith("A")])
    boot = min(min(sides.values()) for sides in record["nominal_terminal_clearance_mm"].values())
    totals, price = read_bom()
    price_delta = Decimal("150")-price
    y=page(pdf,1,7,"A buildable cooling module","Detailed engineering release candidate · 26 November 2026","M4 technical report")
    y=paragraph(pdf,y,"Wakefield SKV606021-AL and Delta AFB0612SH-AF00 remain the selected cooling hardware. "
                "The Rev A module introduces a drilled aluminum foundation, through-fin shroud, fixed metal and mesh guards, "
                "and two hardwired thermal sensors that clear both heater relays.")
    y=art(pdf,production,record,("S02","A02","A04","A07","A09","A10","A11F","A11R","A13L","A13R","A14"),
          kind="installed",y=y-8,height=220)
    y=table(pdf,y,("Digital measure","Rev A result","Nature of evidence"),
            (("Installed envelope"," × ".join(f"{d:.1f}" for d in record["envelope_mm"])+" mm","Rigid nominal CAD"),
             ("Drawing package",f"{counts} mechanical fabrication sheets","Editable generator and vector PDFs"),
             ("Budget",f"USD {price:.2f} with USD 7 contingency","Conditional on site inventory and checkout"),
             ("Heater objective","20 W target at ≤12 V nominal","Actual terminal power measured in M5/M6")),
            (133,150,235))
    note(pdf,y,"Release gate","Use the M4B equipment checklist and landed cart before purchasing. Stock fit and exact fabrication authorization follow at M4C. Commissioning and thermal trials require separate approval.")
    pdf.showPage()

    y=page(pdf,2,7,"Mechanical detail","Indexed parts, retained assembly coordinate system and positive base retention.","M4 technical report")
    y=section(pdf,y,"Air path and guards","Retain a 22 mm transition and 0.60 mm nominal fin-tip gap. The axial fan axis is at Z=5 mm for height fit. "
              "Printed ASA walls and a removable aluminum lid rest on two rigid rails. Captured six-mesh stainless guards and the "
              "bent aluminum tray remain mechanically retained while the seals control normal leakage.")
    y=section(pdf,y,"Load path and service","Four stock-base corners transfer retention to the 6 mm A01 foundation. A02/A07 mount through feet "
              "outside the air path. The HS50's own flange replaces preliminary spring straps. Four M2.5 screws grip the source to the "
              "plate with selected preload and a thin wiped interface. The heater turns across Y, allowing side-facing terminal wires to turn "
              "aft under the metal tray. The removable stand lifts both guards above the bench.")
    y=table(pdf,y,("Fit case","Rev A design value","Later check"),
            (("Sleeved terminal to tray",f"{boot:.2f} mm minimum to CAD guard faces","Actual boot plus lead movement, ≥3 mm"),
             ("Length allowance","130 mm limit, 2.6 mm nominal reserve","Add supplier/frame/keeper stack"),
             ("Profile roof gap","0.30–0.90 mm accepted after fit","Measure all tips and hot/shim allowance"),
             ("26 °C to 66 °C","~0.045 mm vertical ASA/Al mismatch","Measure creep, warp and warm reserve")),
            (131,157,230))
    y=section(pdf,y,"Commercial geometry confidence","Catalog outlines and mounting axes define practical proxies. Wakefield bare bore size and "
              "fin corner tool path, Delta rotor setback, HS50 actual insulated lug/wire envelope and switch/pin mounting surfaces "
              "require incoming measurements. Formed STEP profiles idealize small bend radii. Mesh STEP uses flattened strands.")
    note(pdf,y,"Manufacturing basis","Use the part-level vector sheets and the fabrication traveler. A02/A03 probe and pressure ports stay sealed around the fitted connections. No component relies on structural fin contact.")
    pdf.showPage()

    y=page(pdf,3,7,"Thermal decision","Isolate the orientation effect and quantify the consequence of adding a second joint.","M4 technical report")
    thermal_rows=[]
    for row in thermo["cases"]:
        orientation="M3 longitudinal" if row["footprint"].startswith("long") else "M4 transverse"
        scenario="Nominal 20 W" if row["scenario"]=="nominal" else "Adverse 22 W"
        thermal_rows.append((scenario,orientation,f"{row['core_flow_l_s']:.3f}",
            f"{row['pre_plate_case_c']:.2f}", "–".join(f"{n:.2f}" for n in row["scenarios_case_c"])))
    y=table(pdf,y,("Case","Footprint","Core L/s","FV case °C","With new stack °C"),
            tuple(thermal_rows),(105,111,75,98,129))
    y=section(pdf,y,"Numerical orientation sensitivity","At the retained M3 flow and 30 °C inlet, the 20 × 40 mm transverse patch lowers the "
              "no-new-plate nominal rise by about 0.31 K and the historical adverse result by about 0.95 K. "
              "The computation reused the M3 conjugate model; fine-pair change stays below 0.5% for all four cases. The M3 fine adverse value of 70.96 °C is reproduced.")
    y=section(pdf,y,"Engineering estimate for the extra stack","The added 6 mm aluminum plate gives 0.0449 K/W through the 800 mm² model patch. "
              "A duplicated 0.00017 m²·K/W interface gives 0.0472–0.2125 K/W for two illustrative effective areas, "
              "3600 and 800 mm². Combining produces a sensitivity range applied in series. This range represents two estimates, with unresolved spreading, pressure and actual contact.")
    y=section(pdf,y,"Commissioning decision","The combined adverse temperature with the added stack remains above 70 °C. Prioritize independent "
              "through-fin flow, bypass and local tab/case response; target M3 lower bound 2.25 L/s and upper aggregate stack "
              "0.65 K/W as screening inputs. Current guards, reduced fan-axis height and real joints were not characterized by the historic flow calculation.")
    note(pdf,y,"Protection interaction","The higher nominal estimate is within about 1.5 K of the lower catalog thermostat threshold when interpreted as case temperature. The local mounted tab temperature and nuisance margin must be observed before high-load acceptance.")
    pdf.showPage()

    y=page(pdf,4,7,"Power and protection","Separate current-limited supplies, direct manual interrupt and hardwired thermal latch.","M4 technical report")
    y=section(pdf,y,"Protected electrical architecture","S1 interrupts heater power directly and removes control permission. F1 and F2 protect their respective branches. "
              "Two independent NC thermostats are connected in a segregated control loop. Either opens all coils. Separate relays "
              "KA and KB interrupt actual heater power in series. Eligibility relays and two spring-return reset switches require an observed release followed by fresh action.")
    y=table(pdf,y,("Risk","Digital disposition","Needed evidence"),
            (("One relay NO weld","Each thermostatic trip clears both relays and reset eligibility. The healthy load pole opens.","Equivalent dummy-load tests and controlled separate TSA/TSB tests"),
             ("Shared CTL/SAFE short","Segregate route, sleeve, entry and terminal for each conductor.","Continuity, movement and visual check"),
             ("Source dropout","Optically isolated H monitor removes fixed F permission. F supply loss drops coils.","Source ramps/dips, brownout and held-reset by observation"),
             ("Temperature lag","60 ±5 °C nominal switches. Allow 4 K offset, 5 K lag, 4 K coast and 2 K U.","Fast independent peak, sustained interruption and nuisance check")),
            (115,233,170))
    y=section(pdf,y,"Electrical feasibility","A nominal 6.8 ohm element requires 11.66 V at the lugs for 20 W and 12.23 V for 22 W. "
              "With a high-tolerance hot example and 0.15 ohm loop, 12 V yields about 19.24 W. Source voltage, loop drop and actual guarded "
              "terminal power govern acceptance. The 22 W stress remains computational.")
    note(pdf,y,"Instrumentation independence","DAQ can be disconnected during proof of power interruption and deliberate reset. V-05 requires independent observation of direct power loss and the guarded source peak.")
    pdf.showPage()

    y=page(pdf,5,7,"Verification by stage","Mechanical acceptance, evidence lineage and calibrated experiments.","M4 technical report")
    y=table(pdf,y,("Gate","Digital disposition","Later evidence"),
            (("V-03/V-11","Closed STEP, mm round-trip, no nominal solid interferences, matched parts/drawings.","Supplier fit, drawing release and measured envelope"),
             ("V-04/V-05","Ratings, heat path, protected circuit and independent ideal settled replay.","Current limit, real dropouts, lag, guard reach and actual trip"),
             ("V-06","Itemized conditional price forecast; physical availability unresolved.","Landed quote and final spend ledger"),
             ("V-07/V-08","Channel definitions, data scripts and synthetic benchmark.","Calibration and expanded uncertainties"),
             ("V-01/V-02/V-09","Original two high/one low steady program and guarded criteria.","Actual 20/10 W conditions, temperatures and repeats"),
             ("V-14","Analytical and numerical predictions compared to held-out runs. Freeze calibration and airflow independently.","As-run boundaries and independent flow evidence")),
            (90,244,184))
    y=section(pdf,y,"Acquisition and uncertainty","Independent temperature channels measure the case, sink base, inlet and outlet. "
              "Record heater volts and amps at the lugs, fan branch power and optional tach/pressure. Use calibrated flow or an independently "
              "justified bound and split bypass. Retain immutable raw exports and clock alignment. The expanded goals remain 2 K and 5% for heater power.")
    note(pdf,y,"Evidence labels","CAD fits are digital. The thermal numbers are predictions and engineering sensitivities. Synthetic acquisition exercises are software fixtures. There are no as-built measurements.")
    pdf.showPage()

    y=page(pdf,6,7,"Procurement and access","Stock, shipping, contingency and equipment determine whether the build can start.","M4 technical report")
    y=table(pdf,y,("Budget category","USD","Basis"),tuple((group,f"{cost:.2f}",
       {"Purchased":"Catalog snapshots and component price allowances","Custom stock":"Shop offcuts, printed materials, hardware and harness",
        "Consumable":"Probe interface and test supplies","Borrowed":"Existing covered box, metrology and shop. Availability open.",
        "Logistics":"USPS allowance and location-specific tax/tariff estimate","Reserve":"Physical reserve retained"}[group])
       for group,cost in totals.items())+(("Total",f"{price:.2f}",f"{price_delta:.2f} of headroom to strict 150.00 cap"),),(113,72,333))
    y=section(pdf,y,"Items that control the decision","The checkout date, fee-free E02 enclosure, shared stock, isolated dual supplies, calibrated meters "
              "and temperature reference, fast trip acquisition and protected flow equipment all need confirmed access. Buying the listed new E02 "
              "adds $7.32 before incremental charges. Stock alternatives need exact geometry/ratings and a fresh landed forecast.")
    y=section(pdf,y,"Electrical manufacturing choice","Use a covered external enclosure, fuse holders inside E02, mounted relays and supported point-to-point "
              "wiring. For this one unit a custom PCB would add layout, service and validation work, while the same safety and metrology tasks remain.")
    note(pdf,y,"Director review","Check the machine shop and instrument reservations, actual carts and all offcut allocations. Purchase authorization follows a confirmed landed forecast below $150 including reserve.")
    pdf.showPage()

    y=page(pdf,7,7,"Evidence and release","All sources and software remain local and regenerable.","M4 technical report")
    y=section(pdf,y,"Engineering review","Independent review challenged the relay pin pairs and hold topology, guard/tool interfaces, terminal clearance, "
              "dimensional stack, drawing layout and thermal interpretation. The design was regenerated after corrections. "
              "The review record lists both model checks and matters that need physical evidence.")
    y=table(pdf,y,("Artifact","Repository source / result"),(
            ("Editable CAD + STEP","cad/m4/model.py and design.json · results/m4/production/step"),
            ("Fabrication package","hardware/m4/MANUFACTURING.md · production mechanical drawings"),
            ("Electrical architecture","hardware/m4/ELECTRICAL.md and wire_list.csv · electrical drawing PDF"),
            ("Bench evidence","hardware/m4/COMMISSIONING.md and DAQ.md · experiments/m4daq.py"),
            ("Supplier and independent checks","reviews/m4_research.md and reviews/m4_verification.md"),
            ("Decision and restart","STATUS.md · DECISIONS.md · results/m4/README.md")),
            (175,343))
    y=section(pdf,y,"Physical gates","M4B confirms purchase, cost and equipment. M4C inspects actual hardware, updates dimensions and obtains "
              "fabrication authorization. M5 authorizes identified electrical and thermal trials in stages. M6 uses frozen, separately measured boundary evidence.")
    note(pdf,y,"Primary technical references","Wakefield SKV mechanical drawing, Delta AF00 specification, Ohmite HS datasheet, Sensata 6700 spec, Aratas G2R terminal drawing, Prusament ASA data and Schurter FSM ratings. Source links and limits are in M4 research and electrical records.")
    pdf.showPage()
    pdf.save()


def build_manual(output, production, record):
    pdf=Canvas(str(output/"M4_build_manual.pdf"),pagesize=letter,invariant=1)
    pdf.setAuthor("Project 01 Engineering")
    pdf.setTitle("Project 01 | M4 Rev A shop and commissioning manual")
    y=page(pdf,1,6,"Build manual","Shop sequence, component fit and supervised first power.","Build manual")
    y=art(pdf,production,record,("S02","A02","A04","A07","A09","A10","A11F","A11R","A13L","A13R","A14"),
          kind="installed",y=y,height=247)
    y=section(pdf,y,"Start with the release checklist","Confirm the director's order authorization and equipment commitments. Record actual labels and "
              "measurements on receipt. Use the resulting fit revision for manufacturing; the production files in this package are Rev A provisional.")
    y=section(pdf,y,"Coordinate and part references","X follows the airflow. Y is centered on the sink. Z=0 is the sink's seating face. "
              "A numbers identify custom parts. S numbers identify stock components and their fit proxies. H numbers identify installed hardware. "
              "The external electrical box uses E02/E03.")
    note(pdf,y,"Shop copy","Print the A3 manufacturing drawing pages at actual size and verify the 20 mm scale bar. Read the stated dimensions. "
         "Bench equipment, machining fixtures and the detachable stand are outside the operating envelope.")
    pdf.showPage()

    y=page(pdf,2,6,"Foundation and heater","Set the heat path and positive retention while the module is open.","Build manual")
    y=art(pdf,production,record,("A01","S01","S03","S04L","S04R","S05L","S05R","A12L","A12R"),
          kind="exploded",y=y,height=193)
    y=section(pdf,y,"1 · Make and gauge A01","Face or lap the 6061 blank, establish A and B, and match the sink and heater patterns to measured stock. "
              "Drill and bottom-tap with depth control. Check thread engagement and blind floor. The heater 39.7 mm pitch follows Y. "
              "Use printed sheets and the manufacturing traveler for stock, tolerance and first-article checks.")
    y=section(pdf,y,"2 · Fit S01 and S03","Apply two thin wiped paste layers. Mount the sink through four tested base corners with even preload. "
              "Clamp the heater flange through H02/H03 using the qualified torque. Confirm compound transfer and no rocking. "
              "Install both A12 tabs in the approved orientation and check independent switches and pin clearance.")
    y=section(pdf,y,"3 · Close the hot-side wiring","Fix the central case bead and actual sink-base bead. Sleeve each lug and turn wires toward +X. "
              "Check three-dimensional wire sweep and electrically isolated tabs. Leave the tray off until dry fit and pin inspection are signed.")
    pdf.showPage()

    y=page(pdf,3,6,"Fan and shroud","Keep the guarded air path removable for fit and metrology.","Build manual")
    y=art(pdf,production,record,("A06","A08I","A05","S02","A02","A03L","A03R","A04","A07","A08O","A09"),
          kind="exploded",y=y,height=185)
    y=section(pdf,y,"4 · Assemble the inlet","Stack A06 keeper, A08I mesh, A05 spacer, S02 fan and A02 transition. Use M3 × 45 screws, "
              "appropriate washers and locking nuts. Align the airflow arrow along +X. Check real screw projection, rotor clearance and every cut strand.")
    y=section(pdf,y,"5 · Set the roof","Attach the cold-side rails to A01. Fit both edge fillers and the A04 lid without pulling on fins. Use the "
              "admissible measured tip-gap interval and select an even shim only if required. Add the gasket at butt seams and maintain removable service access.")
    y=section(pdf,y,"6 · Close the exhaust","Attach A07 to A01 and capture A08O with A09. Use four correctly engaged M3 keeper screws. "
              "Confirm all guard faces are continuous and that there is no housing, screw or rotor interference.")
    pdf.showPage()

    y=page(pdf,4,6,"Guard and wiring","Close all surfaces before connecting any source.","Build manual")
    y=art(pdf,production,record,("A10","A11F","A11R","A13L","A13R","A14","S03","S05L","S05R"),
          kind="exploded",y=y,height=176)
    y=section(pdf,y,"7 · Close the tray","Fit the front and rear caps and both rear cable grommets. Secure the cable jackets at the tray. "
              "Check ≥3 mm between insulated terminals and enclosure with expected wire motion. Check the 4 mm probe around lips, rotor openings "
              "and wires while disconnected. Fit the stand with the longer H11 screws.")
    y=section(pdf,y,"8 · Build E02","Use the three electrical sheets and pin-level list. Identify the two switch positions and each relay contact. "
              "Keep H and F power return isolated. Outbound CTL and final SAFE use separate wiring routes. Pull check all cable restraints, install "
              "fuses and close the external cover.")
    y=section(pdf,y,"9 · Freeze the inspection record","Record part IDs, clearances, seating and photos. Verify high-current terminal measurements can be "
              "accessed with insulated sense leads attached while de-energized. Supervisor signs dry inspection before an authorized test.")
    pdf.showPage()

    y=page(pdf,5,6,"Commission in order","Use the approved commissioning procedure for exact conditions, abort and data records.","Build manual")
    y=table(pdf,y,("Order","Qualified action","Record"),
            (("1 · Dry","Check envelope, guards, wiring, terminal-to-metal clearance and cold resistance.","As-built dimensions and electrical map"),
             ("2 · Fan only","Isolate the heater. Check airflow direction, fan electrical power and any installed flow probe.","Voltage/current, static pressure and flow/bypass"),
             ("3 · Dummy load","Prove manual disconnect, each trip and deliberate reset. Evaluate H/F interruption and a single stuck load pole under supervision.","Direct load interruption, fault-scope observations"),
             ("4 · First heat","Use approved low-power temporary ballast and isolated recorder with guards installed. Remove ballast via de-energized procedure before higher tests.","Case/base response and independent trip data"),
             ("5 · Validation","After protection release, freeze calibration and models and perform two independent high-load starts and one low-load run.","Raw logs, uncertainties, checks, deviations")),
            (96,266,156))
    note(pdf,y,"Abort during commissioning","Open manual heater disconnect and H source at the approved limit, an unexpected electrical/thermal result or any fault with guards, probes or fan. Keep safe fan cooling where appropriate and record the peak.")
    pdf.showPage()

    y=page(pdf,6,6,"Shop and bench records","Use the exact documents for the approved revision.","Build manual")
    y=section(pdf,y,"Before shopping","Use the itemized M4 BOM and director checklist. Confirm the no-charge enclosure, calibrated logger and other borrowed "
              "equipment. Attach the exact landed estimate and retain the quote and contingency. Check the shop's costs and facilities separately.")
    y=section(pdf,y,"Before manufacture","Use the incoming traveler and release gate. Record fit and measured geometry. Update CAD parameters, re-run "
              "interference and draw sheets, and obtain the director's exact revision authorization.")
    y=section(pdf,y,"At every power cycle","Access the labeled heater-off control. Keep the heater disconnected when making checks, connect only under the "
              "approved stage, and record events and operator decisions. Disable both power channels before guard removal. Allow surfaces to cool below 40 °C for service.")
    y=table(pdf,y,("Needed record","Contents"),(
            ("Incoming","Commercial ID, actual dimensions, inspector, instrument and photographs"),
            ("As-built","Drawing revision, plate joint, torque, stock, harness labels, measured guard reach"),
            ("Metrology","Channel datums, reference, calibration offsets/uncertainty and timing"),
            ("Results","Raw files, steady windows or trip events, acceptance status and deviations")),
            (126,392))
    pdf.showPage()
    pdf.save()


def publish(production, output):
    record=json.loads((production/"cad_audit.json").read_text())
    thermo=json.loads((ROOT/"results/m4/thermal_sensitivity.json").read_text())
    technical(output,production,record,thermo)
    build_manual(output,production,record)
    electrical(output)
    export_bench(output)
    print("Published M4 report, illustrated build manual, electrical drawings and external bench layout")


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--internal-stage",action="store_true")
    options=parser.parse_args()
    output = run_path(options.output)
    production = run_path(options.production)
    if options.internal_stage:
        publish(production, output)
    else:
        with compute_lock():
            require(shutil.disk_usage(ROOT).free >= 16*GIB, "M4 publication disk reserve")
            output.mkdir(exist_ok=False, parents=True)
            command = [sys.executable, "-m", "hardware.m4.publication", str(production), str(output), "--internal-stage"]
            record = supervise_m4(command, output/"stage.log", output, runtime_env())
            sources = [Path(__file__), ROOT/"hardware/m4/schematic.py", ROOT/"hardware/m4/bench.py",
                       ROOT/"hardware/m4/bom.csv",
                       ROOT/"hardware/m4/ELECTRICAL.md", ROOT/"hardware/m4/wire_list.csv",
                       ROOT/"hardware/m4/COMMISSIONING.md", ROOT/"hardware/m4/MANUFACTURING.md",
                       ROOT/"results/m4/thermal_sensitivity.json", production/"manifest.json"]
            evidence = {"run": record, "source": {str(p.relative_to(ROOT)): digest(p) for p in sources},
                        "files": {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob("*")) if p.is_file()}}
            write_json(output/"manifest.json", evidence)
            require(record["reason"] == "completed", f"Publication {record['reason']}; inspect {output/'stage.log'}")
