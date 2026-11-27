"""Regenerate the M4 point-to-point electrical release drawings."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from cad.m4.drawing import BACKGROUND, BLUE, GRAY, INK, RULE, para, title, txt

ORANGE = HexColor("#9b4f19")


def line(pdf, a, b, color=INK, width=.9):
    pdf.setLineWidth(width)
    pdf.setStrokeColor(color)
    pdf.line(*(v*mm for point in (a,b) for v in point))


def route(pdf, *points, color=INK, width=.9):
    for a,b in zip(points, points[1:]):
        line(pdf, a,b,color,width)


def box(pdf, x, y, w, h, color=INK):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(.8)
    pdf.rect(x*mm,y*mm,w*mm,h*mm)


def node(pdf, x, y, color=INK):
    pdf.setFillColor(color)
    pdf.circle(x*mm,y*mm,1.05*mm,fill=1,stroke=0)


def component(pdf, left, right, y, name, detail, color=INK):
    mid = (left+right)/2
    half = 12
    route(pdf,(left,y),(mid-half,y),color=color)
    route(pdf,(mid+half,y),(right,y),color=color)
    box(pdf,mid-half,y-3,2*half,6,color)
    txt(pdf,mid-half,y+6,name,9,True,color)
    txt(pdf,mid-half,y-9,detail,7.5,color=GRAY)


def contact(pdf, left, right, y, name, pins, nc=False, color=INK):
    mid = (left+right)/2
    route(pdf,(left,y),(mid-3,y),color=color)
    route(pdf,(mid+3,y),(right,y),color=color)
    for x in (mid-3,mid+3):
        route(pdf,(x,y-3),(x,y+3),color=color)
    if nc:
        route(pdf,(mid-4,y-4),(mid+4,y+4),color=color)
    txt(pdf,mid-10,y+6,name,8.5,True,color)
    txt(pdf,mid-9,y-8,pins,7.5,color=GRAY)


def spdt(pdf, x, y, name, color):
    route(pdf, (x-10,y),(x,y),(x+10,y+7),(x+20,y+7),color=color)
    route(pdf, (x+11,y-7),(x+20,y-7),color=color)
    for n in [(x,y),(x+11,y+7),(x+11,y-7)]:
        node(pdf,*n,color=color)
    txt(pdf,x-11,y+12,name,8,True,color)
    txt(pdf,x-7,y-8,"2",7.5,color=GRAY)
    txt(pdf,x+16,y+10,"3 released",7.5,color=GRAY)
    txt(pdf,x+16,y-12,"1 pressed",7.5,color=GRAY)


def diode(pdf, x,y,name,color=INK,k_left=False):
    sign = -1 if k_left else 1
    route(pdf,(x-9,y),(x-3,y),color=color)
    route(pdf,(x+3,y),(x+9,y),color=color)
    route(pdf,(x-sign*3,y-2.5),(x-sign*3,y+2.5),(x+sign*2.4,y),(x-sign*3,y-2.5),color=color)
    route(pdf,(x+sign*3,y-2.5),(x+sign*3,y+2.5),color=color)
    txt(pdf,x-6,y+4.5,name,7.5,color=color)


def power_sheet(pdf):
    title(pdf,"P01-E01","Power, isolation and thermal permission","A","M4C PROVISIONAL  /  M5 VERIFICATION REQUIRED","1/3")
    txt(pdf,27,237,"HEATER  0–12 V ADJUSTABLE     /     2.10 A CURRENT LIMIT",11,True,ORANGE)
    y=215
    txt(pdf,27,y+5,"JH+",8.5,True,ORANGE)
    component(pdf,39,90,y,"F1  3.15 A","Schurter FSM",ORANGE)
    contact(pdf,90,139,y,"S1H","1a–2a",color=ORANGE)
    contact(pdf,139,211,y,"KA Load","4–3",color=ORANGE)
    contact(pdf,211,278,y,"KB Load","4–3",color=ORANGE)
    component(pdf,278,352,y,"S03 Heater","6.8 Ω ±5%",ORANGE)
    route(pdf,(352,y),(366,y),(366,190),(39,190),color=ORANGE)
    txt(pdf,27,187,"JH−",8.5,True,ORANGE)
    node(pdf,139,y,ORANGE)
    route(pdf,(139,215),(139,156),(152,156),color=ORANGE)
    component(pdf,152,191,156,"R1  390 Ω","0.5 W",ORANGE)
    diode(pdf,202,156,"DZ1  3V3",ORANGE,True)
    route(pdf,(191,156),(193,156),color=ORANGE)
    route(pdf,(211,156),(231,156),color=ORANGE)
    node(pdf,219,156,ORANGE)
    route(pdf,(219,156),(219,139),(230,139),color=ORANGE)
    diode(pdf,239,139,"DR1",ORANGE,True)
    route(pdf,(248,139),(262,139),(262,156),(256,156),color=ORANGE)
    box(pdf,227,150,34,27,RULE)
    diode(pdf,240,156,"U1 LED",ORANGE)
    route(pdf,(249,156),(256,156),color=ORANGE)
    route(pdf,(262,139),(273,139),(273,178),(353,178),(353,190),color=ORANGE)
    node(pdf,353,190,ORANGE)
    txt(pdf,233,169,"1       2",8,True,ORANGE)
    txt(pdf,276,157,"U1 has no conductive connection to F.",9,color=GRAY)
    txt(pdf,276,149,"DR1 is anti-parallel to U1's LED.",9,color=GRAY)

    txt(pdf,27,129,"FAN + CONTROL  12 V FIXED     /     0.75 A CURRENT LIMIT",11,True,BLUE)
    y=92
    txt(pdf,27,y+5,"JF+",8.5,True,BLUE)
    component(pdf,39,90,y,"F2  1.0 A","Schurter FSM",BLUE)
    node(pdf,90,y,BLUE)
    route(pdf,(90,92),(90,120),(276,120),color=BLUE)
    component(pdf,276,338,120,"S02 Fan","Red / black blue insulated",BLUE)
    route(pdf,(338,120),(365,120),(365,56),(39,56),color=BLUE)
    txt(pdf,27,54,"JF−",8.5,True,BLUE)
    contact(pdf,90,139,y,"S1F","1b–2b",color=BLUE)
    component(pdf,139,204,y,"Q1 P-channel","S 3 / D 2 / G 1",BLUE)
    contact(pdf,204,247,y,"TSA","CTL → TS_MID",True,BLUE)
    contact(pdf,247,290,y,"TSB","TS_MID → SAFE",True,BLUE)
    route(pdf,(290,92),(336,92),color=BLUE)
    txt(pdf,303,97,"SAFE TO SHEET 2",9,True,BLUE)
    route(pdf,(149,92),(149,71),(154,71),color=BLUE)
    node(pdf,149,92,BLUE)
    component(pdf,154,184,71,"R2  22 kΩ","S to G",BLUE)
    route(pdf,(184,71),(194,71),(194,82),(172,82),(172,89),color=BLUE)
    node(pdf,194,71,BLUE)
    route(pdf,(194,71),(215,71),color=BLUE)
    box(pdf,215,64,37,13,BLUE)
    txt(pdf,225,69,"U1 Photo",8,True,BLUE)
    txt(pdf,217,69,"4C",7,color=BLUE)
    txt(pdf,246,69,"3E",7,color=BLUE)
    route(pdf,(252,71),(262,71),(262,56),color=BLUE)
    node(pdf,262,56,BLUE)
    txt(pdf,27,39,"Use the pin-level wire list for point-to-point wiring and separate JH/JF returns.",8,color=GRAY)
    pdf.showPage()


def ladder(pdf, name, y, color, diodes):
    xleft, xright = 43, 355
    txt(pdf,xleft-10,y+30,f"CHANNEL {name}",11,True,color)
    route(pdf,(xleft,y-29),(xleft,y+22),color=color)
    route(pdf,(xright,y-29),(xright,y+22),color=color)
    txt(pdf,xleft-9,y+24,"SAFE",8,color=color)
    txt(pdf,xright-3,y+24,"JF−",8,color=color)
    route(pdf,(xleft,y),(73,y),color=color)
    spdt(pdf,83,y,f"S{name} RESET",color)
    route(pdf,(103,y+7),(195,y+7),(195,y+15),(204,y+15),color=color)
    contact(pdf,xleft,155,y+19,f"E{name} hold","4–3",color=color)
    route(pdf,(155,y+19),(195,y+19),(195,y+7),color=color)
    node(pdf,195,y+7,color)
    component(pdf,204,xright,y+15,f"E{name} coil","1 (+) / 8 (−)",color)
    route(pdf,(103,y-7),(111,y-7),(111,y-12),color=color)
    contact(pdf,111,169,y-12,f"E{name} permit","5–6",color=color)
    route(pdf,(169,y-12),(195,y-12),(195,y-17),(204,y-17),color=color)
    contact(pdf,xleft,155,y-26,f"K{name} hold","5–6",color=color)
    route(pdf,(155,y-26),(195,y-26),(195,y-12),color=color)
    node(pdf,195,y-12,color)
    component(pdf,204,xright,y-17,f"K{name} coil","1 (+) / 8 (−)",color)
    txt(pdf,365,y+13,diodes[0]+" K→1",8,color=color)
    txt(pdf,365,y+7,"A→8",8,color=color)
    txt(pdf,365,y-19,diodes[1]+" K→1",8,color=color)
    txt(pdf,365,y-25,"A→8",8,color=color)


def controls(pdf):
    title(pdf,"P01-E01","Manual reset and relay hold circuits","A","M4C PROVISIONAL  /  M5 VERIFICATION REQUIRED","2/3")
    ladder(pdf,"A",210,BLUE,("D1","D2"))
    ladder(pdf,"B",119,INK,("D3","D4"))
    y=65
    for words in ("A released RESET moves 2 to 3. A fresh momentary press moves 2 to 1. Wire only after verifying actual terminals.",
                  "SAFE disappears when either thermostat opens. Both heater relay contacts must close before heat is possible.",
                  "D1–D4 are reverse-biased clamps connected directly across the respective coils. Match cathode K to + coil terminal 1.",
                  "A deliberate press of both channels is required after power-up or trip. Press independently and release after each action."):
        y=para(pdf,31,y,355,words,9)
    pdf.showPage()


def wiring_and_panel(pdf):
    title(pdf,"P01-E02 / E03","Bench box and harness layout","A","M4C PROVISIONAL  /  MATCH EXACT SWITCH AND BOX","3/3")
    txt(pdf,29,239,"LID PLAN  1:1",10,True,BLUE)
    x,y=35,158
    box(pdf,x,y,120,65)
    for center,name,diam in ((24,"S1 HEATER OFF",20.2),(64,"SA RESET A",6.35),(94,"SB RESET B",6.35)):
        cx,cy=x+center,y+32.5
        pdf.setStrokeColor(BLUE)
        if center==24:
            pdf.setDash(3,2)
        pdf.circle(cx*mm,cy*mm,diam/2*mm,fill=0)
        pdf.setDash()
        if center == 24:
            route(pdf,(cx+10.,cy-1.1),(cx+11.,cy-1.1),(cx+11.,cy+1.1),(cx+10.,cy+1.1),color=BLUE)
        txt(pdf,cx-13,cy+15,name,8,True,BLUE)
        txt(pdf,cx-10,cy-15,f"X {center:g}, Y 32.5",8,color=GRAY)
    txt(pdf,35,147,"S1: Ø20.20 +0/−0.10, keyed per ZF Rev H, Fig. 1 (1.5–2.5 thick).",8,color=GRAY)
    txt(pdf,35,141,"Key 2.20 +0.10/0 at 11.00 radius along lid X. Reset Ø6.35. See ZF drawings.",8,color=GRAY)
    txt(pdf,35,135,"Cable entry guide each end: 2× nominal Ø8 at Y17/48, Z17. Match gland.",8,color=GRAY)

    txt(pdf,196,239,"INSULATED SUPPORT E03  1:1",10,True,BLUE)
    box(pdf,198,171,104,52)
    for px,py,t in ((205,174,"KA"),(237,174,"KB"),(205,208,"EA"),(237,208,"EB")):
        box(pdf,px,py,29,13,BLUE)
        txt(pdf,px+5,py+5,t,9,True,BLUE)
    for px,py,t in ((271,174,"H FUSE"),(271,210,"F FUSE"),(270,193,"U1 / Q1")):
        box(pdf,px,py,25,8,RULE)
        txt(pdf,px+3,py+2,t,8,color=GRAY)
    for px,py in ((201,174),(299,174),(201,220),(299,220)):
        pdf.setStrokeColor(INK)
        pdf.circle(px*mm,py*mm,1.65*mm,fill=0)
    para(pdf,196,160,201,
         "Fit 104 × 52 FR-4 1.6 mm to actual case bosses. Mounting clearance Ø3.30, corners 3 mm inward. "
         "If stock holes conflict use insulating standoffs on actual centers and mark as built. Relay footprint "
         "from exact supplier drawing p. 11. Central Y band is free of upright relays and fuse holders. Install U1/Q1 low-profile. Verify lid/lever clearance before drilling.",8.5,11)

    txt(pdf,32,111,"HARNESS LANDING AND ROUTING",10,True,BLUE)
    for px,py,w,h,words in ((35,78,56,17,"JH  H source pair"),(35,51,56,17,"JF  F source pair"),
                             (146,61,90,36,"E02  F1/F2 + relay assembly"),
                             (278,78,106,17,"Heater and TSA outbound route"),
                             (278,51,106,17,"Fan and TSB final SAFE route")):
        box(pdf,px,py,w,h,RULE)
        txt(pdf,px+3,py+h/2-1,words,9,True,INK)
    route(pdf,(91,86),(146,86),color=ORANGE)
    route(pdf,(91,60),(116,60),(116,67),(146,67),color=BLUE)
    route(pdf,(236,86),(278,86),color=ORANGE)
    route(pdf,(236,67),(260,67),(260,60),(278,60),color=BLUE)
    para(pdf,34,44,357,
         "Retain segregated protected openings per electrical traveler. Complete the point-to-point wire checklist, "
         "continuity, isolation, cable pull test and dummy-load verification before connecting the module.",8.5,11)
    pdf.showPage()


def render(output):
    pdf=Canvas(str(Path(output)/"Electrical_drawings.pdf"),pagesize=landscape(A3),invariant=1)
    pdf.setTitle("P01-E01/02/03 Electrical schematic and wiring, revision A")
    pdf.setAuthor("Project 01 Engineering")
    power_sheet(pdf)
    controls(pdf)
    wiring_and_panel(pdf)
    pdf.save()
