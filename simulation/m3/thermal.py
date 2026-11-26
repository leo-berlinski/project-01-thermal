"""Conservative Cartesian finite volumes for conjugate solid/channel heat transfer."""
from math import pi

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from analysis.model import rectangular_darcy_poiseuille

from .correlations import film


class Balance:
    """Conductive links are reciprocal. An advective link has a prescribed direction."""

    def __init__(self, count):
        self.diagonal = np.zeros(count)
        self.rhs = np.zeros(count)
        self.off_diagonal = []

    def link(self, first, second, conductance):
        first, second, conductance = np.broadcast_arrays(first, second, conductance)
        first, second, conductance = first.ravel(), second.ravel(), conductance.ravel()
        np.add.at(self.diagonal, first, conductance)
        np.add.at(self.diagonal, second, conductance)
        self.off_diagonal.extend(((first, second, -conductance), (second, first, -conductance)))

    def advection(self, cells, capacity):
        # The upstream boundary carries zero sensible enthalpy relative to inlet.
        self.diagonal[cells] += capacity
        self.off_diagonal.append((cells[1:], cells[:-1], np.full(len(cells) - 1, -capacity)))

    def solve(self):
        indices = np.arange(self.rhs.size)
        entries = [(indices, indices, self.diagonal), *self.off_diagonal]
        rows, columns, values = (np.concatenate(part) for part in zip(*entries, strict=True))
        matrix = coo_matrix((values, (rows, columns)), shape=(len(indices), len(indices))).tocsr()
        temperature = spsolve(matrix.tocsc(), self.rhs)
        return temperature, float(np.max(np.abs(matrix @ temperature - self.rhs)))


def thickness_edges(parts, n):
    return np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b in zip(parts[:-1], parts[1:])]
                          + [np.asarray(parts[-1:])])


def overlap(edges, left, right):
    return np.maximum(0, np.minimum(edges[1:], right) - np.maximum(edges[:-1], left))


def solve(geometry, air, solid, core_flow, heater_w, refinement, bank_imbalance=0.0,
          fin_edge_margin_m=0.0, method="plate-fin", center_depletion=0.0):
    """One advective control volume per channel and axial interval, inner fin sides only."""
    g = geometry
    n, t, gap = g.fin_count, g.fin_thickness_m, g.gap_m
    channel_count = n - 1
    x = np.linspace(0, g.length_m, 8 * refinement + 1)
    profile = [0.]
    for j in range(n):
        if j:
            profile.append(profile[-1] + gap)
        profile.append(profile[-1] + t)
    y = thickness_edges(profile, refinement) + fin_edge_margin_m
    channel_offset = 0
    if fin_edge_margin_m:
        y = np.concatenate((np.linspace(0, fin_edge_margin_m, refinement + 1)[:-1], y,
                            np.linspace(y[-1], g.width_m + 2 * fin_edge_margin_m, refinement + 1)[1:]))
        channel_offset = refinement
    zb = 2 * refinement
    z = np.concatenate((np.linspace(0, g.base_thickness_m, zb + 1),
                        g.base_thickness_m + np.linspace(0, g.fin_height_m, 4 * refinement + 1)[1:]))
    dx, dy, dz = map(np.diff, (x, y, z))
    nx, ny, nz = len(dx), len(dy), len(dz)
    fin = ((np.arange(ny) - channel_offset) // refinement) % 2 == 0
    if fin_edge_margin_m:
        fin[:refinement] = fin[-refinement:] = False
    present = np.broadcast_to((np.arange(nz)[None, :] < zb) | fin[:, None], (nx, ny, nz))
    ids = np.full((nx, ny, nz), -1)
    solid_count = np.count_nonzero(present)
    ids[present] = np.arange(solid_count)
    fluids = solid_count + np.arange(channel_count * nx).reshape(channel_count, nx)
    system = Balance(solid_count + fluids.size)
    k = solid.conductivity_w_mk
    for axis, cell_widths in enumerate((dx, dy, dz)):
        first = [slice(None)] * 3
        second = first.copy()
        first[axis] = slice(None, -1)
        second[axis] = slice(1, None)
        left, right = ids[tuple(first)], ids[tuple(second)]
        live = (left >= 0) & (right >= 0)
        dimensions = [dx, dy, dz]
        dimensions[axis] = 1 / (0.5 * (cell_widths[:-1] + cell_widths[1:]))
        conductance = k * np.einsum("i,j,k->ijk", *dimensions)
        system.link(left[live], right[live], conductance[live])

    half_x, half_y = g.source_length_m / 2, g.source_width_m / 2
    patch = np.outer(overlap(x, g.length_m / 2 - half_x, g.length_m / 2 + half_x),
                     overlap(y, y[-1] / 2 - half_y, y[-1] / 2 + half_y))
    source_area = g.source_area_m2
    q = heater_w * patch / source_area
    system.rhs[ids[:, :, 0]] = q
    # Linear bank bias conserves bulk flow, with end channels at (1 +/- bias) times mean.
    lateral = np.linspace(-1, 1, channel_count)
    weights = (1 + bank_imbalance * lateral) * (1 - center_depletion * (1 - lateral**2))
    flows = core_flow * weights / weights.sum()
    capacities = air.density_kg_m3 * air.cp_j_kgk * flows
    wetted_area = 2 * g.length_m * g.fin_height_m
    h_values = []
    modifications = []
    for channel, (cells, flow, capacity) in enumerate(zip(fluids, flows, capacities, strict=True)):
        h, _, modified = film(g, air, solid, flow, method)
        modifications.append(modified)
        h_values.append(h)
        left = channel_offset + (2 * channel + 1) * refinement - 1
        right = channel_offset + (2 * channel + 2) * refinement
        area = np.outer(dx, dz[zb:])
        for index in (left, right):
            conductance = area / (1 / h + 0.5 * dy[index] / k)
            system.link(ids[:, index, zb:], cells[:, None], conductance)
        system.advection(cells, capacity)

    field, resid = system.solve()
    np.testing.assert_allclose(patch.sum(), source_area, rtol=1e-12)
    power_density = heater_w / source_area
    # Add a half-cell correction to recover the heater-footprint boundary mean.
    face_rise = np.sum(patch * (field[ids[:, :, 0]] + power_density * dz[0] / (2 * k))) / source_area
    interface = ((solid.film_thickness_m / solid.film_conductivity_w_mk + solid.dry_contact_m2k_w)
                 / source_area)
    case_rise = face_rise + heater_w * (interface + solid.case_to_footprint_k_w)
    outlet = field[fluids[:, -1]]
    removed = float(capacities @ outlet)
    cell_temp = np.full(ids.shape, np.nan)
    cell_temp[present] = field[ids[present]]
    cell_volume = np.einsum("i,j,k->ijk", dx, dy, dz)[present]
    np.testing.assert_allclose(cell_volume.sum(),
                               g.volume_m3 + 2 * fin_edge_margin_m * g.length_m * g.base_thickness_m,
                               rtol=1e-10)
    metrics = dict(refinement=refinement, solid_cells=int(solid_count), fluid_cells=int(fluids.size),
                   minimum_cell_volume_m3=float(cell_volume.min()), solid_volume_m3=float(cell_volume.sum()),
                   source_area_m2=float(patch.sum()), inner_fin_area_m2=wetted_area * channel_count,
                   linear_relative_residual=resid / heater_w, heat_in_w=float(q.sum()),
                   heat_out_w=removed, relative_energy_defect=abs(removed - heater_w) / heater_w,
                   relative_airflow_defect=abs(float(flows.sum()) - core_flow) / core_flow,
                   heater_case_rise_k=float(case_rise), source_base_rise_k=float(face_rise),
                   solid_max_cell_rise_k=float(np.nanmax(cell_temp)),
                   outlet_mixed_core_rise_k=float(removed / capacities.sum()),
                   local_h_w_m2k_min_max=[min(h_values), max(h_values)],
                   local_modified_re_min_max=[min(modifications), max(modifications)])
    fields = dict(x_m=x, y_m=y, z_m=z, solid_rise_k=cell_temp, channel_rise_k=field[fluids],
                  channel_flow_m3_s=flows)
    return metrics, fields


def benchmarks():
    # Uniform flux at one face; series conduction and external Robin at opposite face.
    n, k, length, area, h, power = 12, 4.0, .05, .01, 100., 8.
    dx = length / n
    slab = Balance(n)
    indices = np.arange(n)
    slab.link(indices[:-1], indices[1:], k * area / dx)
    slab.diagonal[-1] += area / (1 / h + dx / (2 * k))
    slab.rhs[0] = power
    field, _ = slab.solve()
    slab_rise = field[0] + power * dx / (2 * k * area)
    slab_exact = power / area * (length / k + 1 / h)

    # Isothermal wall at one kelvin, unit capacity rate, NTU = 1.25.
    cells = np.arange(256)
    plug = Balance(len(cells))
    plug.advection(cells, 1.)
    conductance = 1.25 / len(cells)
    plug.diagonal += conductance
    plug.rhs[:] = conductance
    fluid, _ = plug.solve()
    plug_exact = -np.expm1(-1.25)

    references = {}
    for aspect in (0.08, 0.12, 0.25, 0.5, 1.0):
        odd = np.arange(1, 400, 2)
        correction = 1 - 192 * aspect / pi**5 * np.sum(np.tanh(odd * pi / (2 * aspect)) / odd**5)
        exact = 96 / ((1 + aspect)**2 * correction)
        model = rectangular_darcy_poiseuille(aspect)
        references[str(aspect)] = dict(exact=exact, model=model, relative_error=abs(model/exact - 1))
    results = dict(slab=dict(exact=slab_exact, model=slab_rise,
                             relative_error=abs(slab_rise/slab_exact - 1)),
                   plug=dict(exact=plug_exact, model=fluid[-1],
                             relative_error=abs(fluid[-1]/plug_exact - 1)), friction=references)
    if max(results["slab"]["relative_error"], results["plug"]["relative_error"],
           *(row["relative_error"] for row in references.values())) > .02:
        raise ValueError("M3 numerical benchmark outside 2%")
    return results
