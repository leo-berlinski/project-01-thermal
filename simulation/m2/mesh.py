"""Gmsh STEP imprint, structured hex generation and strict MSH import."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import product

import gmsh
import numpy as np

from .common import require, write_json

ATOL = 1e-10
REGIONS = ("solid", "fluid")
SURFACES = ("heater", "interface", "wall", "inlet", "outlet",
            "solid_left", "solid_right", "span_solid", "span_fluid")


@dataclass(frozen=True)
class Grid:
    x: np.ndarray
    y: np.ndarray
    span: float
    solid_rows: int


def bounds_match(actual, expected):
    return np.allclose(actual, expected, rtol=1e-7, atol=ATOL)


def point(tag):
    return np.array(gmsh.model.getValue(0, abs(tag), []))


def surface_name(axis, coord, region, geometry):
    if region == "interface":
        require(axis == 1 and abs(coord) <= ATOL, "Interface is off its CAD datum")
        return "interface"
    g = geometry
    if axis == 2 and min(abs(coord), abs(coord - g.span)) <= ATOL:
        return f"span_{region}"
    if axis == 0:
        if abs(coord) <= ATOL:
            return "inlet" if region == "fluid" else "solid_left"
        if abs(coord - g.length) <= ATOL:
            return "outlet" if region == "fluid" else "solid_right"
    if axis == 1 and region == "solid" and abs(coord + g.base) <= ATOL:
        return "heater"
    if axis == 1 and region == "fluid" and abs(coord - g.gap) <= ATOL:
        return "wall"
    raise ValueError(f"Unknown surface at {axis=} {coord=} {region=}")


@contextmanager
def session():
    gmsh.initialize([], readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.option.setNumber("General.Verbosity", 3)
        yield
    finally:
        gmsh.finalize()


def mesh_step(case, cad_dir, path, multiplier):
    g = case.geometry
    nx, nf, ns = case.cells(multiplier)
    with session():
        gmsh.model.add(case.case_id)
        gmsh.option.setString("Geometry.OCCTargetUnit", "M")
        gmsh.option.setNumber("Geometry.Tolerance", 1e-10)
        gmsh.option.setNumber("Mesh.MshFileVersion", 4.1)
        gmsh.option.setNumber("Mesh.Binary", 0)
        occ = gmsh.model.occ
        imported = {}
        for name in REGIONS:
            volume = occ.importShapes(str(cad_dir / f"{name}.step"), highestDimOnly=True)
            require(len(volume) == 1 and volume[0][0] == 3, f"Expected one STEP volume for {name}")
            imported[name] = volume
        _, ancestry = occ.fragment(imported["solid"], imported["fluid"])
        occ.synchronize()
        require(len(ancestry) == 2 and all(len(item) == 1 for item in ancestry),
                "STEP imprint did not retain exactly one body per region")
        body = {mapping[0][1]: name for name, mapping in zip(REGIONS, ancestry)}
        require(len(body) == 2 and len(gmsh.model.getEntities(3)) == 2, "Imprint region count changed")
        for tag, name in body.items():
            volume = occ.getMass(3, tag)
            target = np.prod(np.diff(g.boxes()[name], axis=0))
            require(np.isclose(volume, target, rtol=1e-7, atol=0), f"STEP-to-Gmsh volume error in {name}")
            gmsh.model.addPhysicalGroup(3, [tag], name=name)
            gmsh.model.mesh.setTransfiniteVolume(tag)

        patches = {name: [] for name in SURFACES}
        for _, tag in gmsh.model.getEntities(2):
            owners = gmsh.model.getAdjacencies(2, tag)[0]
            require(len(owners) in (1, 2), f"Unexpected region adjacency for surface {tag}")
            center = occ.getCenterOfMass(2, tag)
            recursively = gmsh.model.getBoundary([(2, tag)], oriented=False, recursive=True)
            coordinates = np.array([point(vertex) for _, vertex in recursively])
            flat = np.flatnonzero(np.ptp(coordinates, axis=0) <= ATOL)
            require(len(coordinates) == 4 and len(flat) == 1, "Nonrectangular coupon surface")
            axis = flat[0]
            region = "interface" if len(owners) == 2 else body[owners[0]]
            patches[surface_name(axis, center[axis], region, g)].append(tag)
            gmsh.model.mesh.setTransfiniteSurface(tag)
            gmsh.model.mesh.setRecombine(2, tag)
        require(all(patches.values()) and len(patches["interface"]) == 1, "Missing or duplicated interface")
        for name, tags in patches.items():
            gmsh.model.addPhysicalGroup(2, tags, name=name)

        for _, tag in gmsh.model.getEntities(1):
            boundary = gmsh.model.getBoundary([(1, tag)], oriented=False)
            ends = np.array([point(v) for dim, v in boundary])
            axis = np.argmax(np.ptp(ends, axis=0))
            counts = (nx, ns if ends[:, 1].mean() < 0 else nf, 1)
            gmsh.model.mesh.setTransfiniteCurve(tag, counts[axis] + 1)
        gmsh.model.mesh.generate(3)
        gmsh.write(str(path))


def block_elements(dim, name, physical):
    ids, node_blocks = [], []
    element_type, nodes_per_element = (5, 8) if dim == 3 else (3, 4)
    for entity in gmsh.model.getEntitiesForPhysicalGroup(dim, physical):
        types, tags, nodes = gmsh.model.mesh.getElements(dim, entity)
        require(list(types) == [element_type], f"{name} has wrong element type")
        ids.extend(tags[0].tolist())
        node_blocks.extend(nodes[0].reshape(-1, nodes_per_element).tolist())
    require(ids, f"Empty physical group {name}")
    return ids, node_blocks


def read_mesh(case, path, multiplier):
    """Consume all exported cells and boundary connectivity before building solver axes."""
    g = case.geometry
    nx, nf, ns = case.cells(multiplier)
    with session():
        gmsh.open(str(path))
        groups = {(dim, gmsh.model.getPhysicalName(dim, tag)): tag
                  for dim, tag in gmsh.model.getPhysicalGroups()}
        expected = {(3, name) for name in REGIONS} | {(2, name) for name in SURFACES}
        require(set(groups) == expected, "Mesh physical names or dimensions differ from solver inputs")
        node_ids, coordinates, _ = gmsh.model.mesh.getNodes()
        xyz = coordinates.reshape(-1, 3)
        axes = [np.unique(np.round(column, 12)) for column in xyz.T]
        x, y, z = axes
        require([len(a) for a in axes] == [nx + 1, ns + nf + 1, 2], "Unexpected grid topology")
        for actual, target in zip(axes, (np.linspace(0, g.length, nx + 1),
                                        np.r_[np.linspace(-g.base, 0, ns + 1), np.linspace(0, g.gap, nf + 1)[1:]],
                                        np.array([0, g.span]))):
            require(bounds_match(actual, target), "Mesh axes differ from CAD or intended refinement")
        require(np.max(np.abs(xyz - np.round(xyz, 12))) <= ATOL, "Coordinate normalization failed")
        labels = {int(tag): tuple(int(i) for i in indices) for tag, indices in zip(
            node_ids, np.column_stack([np.searchsorted(a, np.round(c, 12)) for a, c in zip(axes, xyz.T)]))}
        require(len(set(labels.values())) == len(labels), "Coincident nodes with separate IDs")
        dims = [np.diff(a) for a in axes]
        require(all(np.all(d > 0) for d in dims), "Nonpositive grid width")

        def topology(nodes, dimension):
            coordinates = [labels[tag] for tag in nodes]
            limits = [sorted(set(values)) for values in zip(*coordinates)]
            active = [i for i, indices in enumerate(limits) if len(indices) == 2]
            require(len(active) == dimension and all(len(items) <= 2 for items in limits)
                    and set(product(*limits)) == set(coordinates), "Invalid orthogonal cell or face")
            lo = tuple(items[0] for items in limits)
            require(all(limits[i][1] - lo[i] == 1 for i in active), "Nonadjacent cell/face nodes")
            return lo, active

        occupied = set()
        faces = {}
        volume = Counter()
        all_elements = []
        for name in REGIONS:
            tags, cells = block_elements(3, name, groups[3, name])
            all_elements.extend(tags)
            require(len(cells) == nx * (ns if name == "solid" else nf), "Region cell count mismatch")
            for nodes in cells:
                lo, _ = topology(nodes, 3)
                require(lo not in occupied and (lo[1] < ns) == (name == "solid"), "Duplicate or wrong-region cell")
                occupied.add(lo)
                volume[name] += np.prod([dims[axis][index] for axis, index in enumerate(lo)])
                for axis in range(3):
                    for index in (0, 1):
                        base = list(lo)
                        base[axis] += index
                        faces.setdefault((axis, *base), []).append(name)
            require(np.isclose(volume[name], np.prod(np.diff(g.boxes()[name], axis=0)),
                               rtol=1e-7, atol=0), "Meshed volume disagrees with CAD")
        require(len(all_elements) == len(set(all_elements)), "Overlapping volume element IDs")
        require(len(all_elements) == sum(len(tags) for tags in gmsh.model.mesh.getElements(3)[1]),
                "Unassigned volume cells")
        boundary = {key for key, names in faces.items() if len(names) == 1 or len(set(names)) == 2}
        require(all(len(names) <= 2 for names in faces.values()), "Nonmanifold mesh")
        seen = set()
        areas, face_counts = Counter(), Counter()
        for name in SURFACES:
            _, elements = block_elements(2, name, groups[2, name])
            for nodes in elements:
                lo, active = topology(nodes, 2)
                axis = next(i for i in range(3) if i not in active)
                key = (axis, *lo)
                require(key in boundary and key not in seen, "Missing owner or duplicate physical face")
                owners = faces[key]
                region = "interface" if len(owners) == 2 else owners[0]
                require(name == surface_name(axis, axes[axis][lo[axis]], region, g),
                        "Physical face label and owner mismatch")
                seen.add(key)
                areas[name] += np.prod([dims[i][lo[i]] for i in active])
                face_counts[name] += 1
        require(seen == boundary, "Physical faces do not cover the solver boundaries")
        target_areas = {"heater": g.length * g.span, "interface": g.length * g.span, "wall": g.length * g.span,
                        "inlet": g.gap * g.span, "outlet": g.gap * g.span,
                        "solid_left": g.base * g.span, "solid_right": g.base * g.span,
                        "span_solid": 2 * g.base * g.length, "span_fluid": 2 * g.gap * g.length}
        require(all(np.isclose(areas[k], value, rtol=1e-7, atol=0) for k, value in target_areas.items()),
                "Patch area mismatch")
        qualities = gmsh.model.mesh.getElementQualities(all_elements, "minSJ")
        require(np.all(np.isfinite(qualities)) and np.min(qualities) >= .99, "Mesh scaled Jacobian below limit")
        aspect_max = max(np.max(d) for d in dims) / min(np.min(d) for d in dims)
        report = {
            "cells": len(all_elements), "counts_x_fluid_solid": [nx, nf, ns],
            "format": "Gmsh MSH 4.1 (coordinates in m)", "nodes": len(labels),
            "region_volume_m3": dict(volume), "boundary_area_m2": dict(areas),
            "boundary_quads": dict(face_counts), "min_scaled_jacobian": float(np.min(qualities)),
            "maximum_aspect_ratio_bound": float(aspect_max),
            "x_width_m": float(np.diff(x).max()), "y_width_range_m": [float(np.diff(y).min()), float(np.diff(y).max())],
            "z_width_m": float(z[1] - z[0]),
        }
        return Grid(x, y, float(z[1] - z[0]), ns), report


def generate(case, output):
    reports = {}
    for multiplier in case.multipliers:
        path = output / f"mesh_{multiplier}.msh"
        mesh_step(case, output, path, multiplier)
        _, reports[str(multiplier)] = read_mesh(case, path, multiplier)
    write_json(output / "mesh.json", reports)
