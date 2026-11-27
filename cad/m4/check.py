"""Geometry checks, STEP export and identity evidence."""
from io import BytesIO
from itertools import combinations
from pathlib import Path

from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from build123d import Compound, Unit, export_step, import_step

from simulation.m2.common import write_json
from simulation.m3.cad import properties


def close(first, second, tolerance=0.001):
    return abs(first - second) <= tolerance


def bounds(shape):
    b = shape.bounding_box()
    return tuple(b.min), tuple(b.max)


def check_collisions(parts):
    """Contact and intentional effective screw-to-thread boundaries have zero volume."""
    pairs = []
    for (a, aa), (b, bb) in combinations([(part, bounds(part.shape)) for part in parts], 2):
        if all(min(high_a, high_b) - max(low_a, low_b) > .0001
               for low_a, high_a, low_b, high_b in zip(*aa, *bb)):
            overlap = a.shape.intersect(b.shape)
            # OCCT reports no intersection or a ShapeList for disjoint Compound pairs.
            volume = sum(s.volume for s in overlap.solids()) if overlap else 0.0
            if volume > .02:
                pairs.append([a.id, b.id, round(volume, 6)])
    return pairs


def measured(shape):
    result = properties(shape)
    total = 0.0
    for solid in shape.solids():
        mass = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid.wrapped, mass, 1e-10, True, False)
        total += mass.Mass()
    result["volume_mm3"] = total
    return result


def export(shape, path):
    props = measured(shape)
    if not all(props[key] for key in ("solid_count", "valid", "closed")):
        raise ValueError(f"Invalid shape {path.name}: {props}")
    data = BytesIO()
    if not export_step(shape, data, unit=Unit.MM, timestamp="2026-11-26T00:00:00"):
        raise ValueError(f"Failed STEP export for {path.name}")
    path.write_bytes(data.getvalue())
    replay = measured(import_step(path))
    if any(props[key] != replay[key] for key in ("solid_count", "valid", "closed")):
        raise ValueError(f"STEP topology changed for {path.name}")
    for first, second in zip(props["bounds_mm"], replay["bounds_mm"], strict=True):
        if not all(close(x, y) for x, y in zip(first, second, strict=True)):
            raise ValueError(f"STEP bounds changed for {path.name}")
    if not close(props["volume_mm3"], replay["volume_mm3"], max(1e-5, props["volume_mm3"] * 2e-6)):
        raise ValueError(f"STEP volume changed for {path.name}: {props['volume_mm3']} to {replay['volume_mm3']}")
    return props


def package(parts, installed, fixture, root: Path):
    from copy import copy

    step = root / "step"
    step.mkdir(exist_ok=True, parents=True)
    installed_shape = Compound(label="P01-000 installed module", children=[copy(p.shape) for p in installed])
    fixture_shape = Compound(label="P01-001 with detachable stand", children=[copy(p.shape) for p in fixture])
    collisions = check_collisions(installed)
    fixture_collisions = check_collisions(fixture)
    all_bounds = bounds(installed_shape)
    dims = [round(u-l, 4) for l, u in zip(*all_bounds)]
    stand_dims = [round(u-l, 4) for l, u in zip(*bounds(fixture_shape))]
    terminal_checks = {}
    for boot in ("S05L", "S05R"):
        terminal_checks[boot] = {guard: round(parts[boot].shape.distance_to(parts[guard].shape), 4)
                                 for guard in ("A10", "A11F", "A11R")}
    record = {"unit": "mm", "envelope_mm": dims, "with_fixture_mm": stand_dims,
              "nominal_terminal_clearance_mm": terminal_checks,
              "limits_mm": [130, 100, 65], "required_margin_mm": [1., 0., .8],
              "interferences": collisions, "fixture_interferences": fixture_collisions,
              "parts": {}}
    write_json(root / "cad_audit.json", record)
    if min(distance for sites in terminal_checks.values() for distance in sites.values()) < 3.0:
        raise ValueError(f"Nominal insulated terminal clearance failed: {terminal_checks}")
    if collisions or fixture_collisions:
        raise ValueError(f"Rigid-body interference {collisions}; fixture {fixture_collisions}")
    if any(a+b > c+1e-5 for a, b, c in zip(dims, record["required_margin_mm"], record["limits_mm"])):
        raise ValueError(f"Envelope or reserve exceeded: {dims}")
    for part in parts.values():
        part_record = export(part.shape, step / f"{part.id}.step")
        if part.id.startswith("A") and part_record["solid_count"] != 1:
            raise ValueError(f"{part.id} requires a single connected envelope")
        record["parts"][part.id] = part_record | {
            "name": part.name, "category": part.category, "material": part.material,
            "dimensions": part.dimensions, "notes": part.notes}
    for id, assembly in (("P01-000", installed_shape), ("P01-001", fixture_shape)):
        record["parts"][id] = export(assembly, step / f"{id}.step")
    write_json(root / "cad_audit.json", record)
    return record
