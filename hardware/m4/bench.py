"""Nominal external point-to-point bench-box fit reference in mm."""
from copy import copy

from build123d import Compound

from cad.m4.check import check_collisions, export
from cad.m4.model import Part
from simulation.m3.cad import axial_hole, box, vertical_hole
from simulation.m2.common import write_json


def export_bench(output):
    # Origin is a nominal outside lower left. Confirm actual E02 case and bosses.
    shell = box(0,120,0,65,0,37.8) - box(2.,118.,2.,63.,2.,40.)
    for x0 in (-.1,117.9):
        for y in (17.,48.):
            shell -= axial_hole(x0,y,17.,2.2,4.)
    cover = box(0,120,0,65,37.8,39.8)
    for x, radius in ((24.,10.1),(64.,3.175),(94.,3.175)):
        cover -= vertical_hole(x,32.5,37.7,2.2,radius)
    cover -= box(33.9,35.,31.4,33.6,37.7,39.9)
    mount = box(8,112,6.5,58.5,5.8,7.4)
    for x in (11.,109.):
        for y in (9.5,55.5):
            mount -= vertical_hole(x,y,5.7,1.8,1.65)
    parts = []
    def put(id, name, shape, category, material):
        parts.append(Part(id,name,shape,category,material))

    put("E02-body", "Covered box body with grommet pilots", shell, "polymer", "ABS nominal 2 mm")
    put("E02-lid", "Lid with switches", cover, "polymer", "ABS nominal 2 mm")
    put("E03", "Point-to-point support", mount, "commercial", "Insulating FR-4 1.6 mm blank")
    for id,x,y,h in (("KA",15,9.5,25.5),("KB",47,9.5,25.5),
                    ("EA",15,43.5,25.5),("EB",47,43.5,25.5)):
        put(id, "G2R-2A relay body", box(x,x+29,y,y+13,7.4,7.4+h), "commercial", "keep-out")
    for id,y in (("E-FH1",10.),("E-FH2",45.5)):
        put(id, "5x20 fuse holder envelope", box(81.,107.,y,y+10,7.4,20.8), "guard", "keep-out")
    put("E-Q1", "U1 and low-profile Q1 footprint", box(80,105,27.5,36.5,7.4,15.4), "commercial", "keep-out")
    for id,x,w,r in (("E-S1",24.,26.,10.),("E-SA",64.,14.,7.),("E-SB",94.,14.,7.)):
        put(id, "Lid switch under-body", box(x-w/2,x+w/2,32.5-r,32.5+r,24,37.8), "commercial", "keep-out")
    collisions = check_collisions(parts)
    if collisions:
        raise ValueError(f"Nominal external enclosure board/covers interfere: {collisions}")
    path = output/"bench_step"
    path.mkdir()
    records = {}
    for part in parts[:3]:
        records[part.id] = export(part.shape,path/f"{part.id}.step")
    assembly = Compound(label="P01-E00 external bench box nominal layout",
                        children=[copy(part.shape) for part in parts])
    records["P01-E00"] = export(assembly,path/"P01-E00.step")
    write_json(output/"bench_fit.json", {
        "status": "M4C provisional; external enclosure and vendor keep-outs are nominal",
        "interferences": collisions, "records": records,
        "excluded": ["actual molded bosses", "lead bends and strain grips", "copper electrical wiring",
                     "fastener styles and insulation materials"],
    })
