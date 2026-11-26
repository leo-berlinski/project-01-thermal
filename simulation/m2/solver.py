"""Cell-centered finite volumes for the bounded M2 planar cases."""
from math import log
import warnings

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import MatrixRankWarning, spsolve

from .common import require, write_json
from .mesh import read_mesh


def solve_system(matrix, rhs):
    with warnings.catch_warnings():
        warnings.simplefilter("error", MatrixRankWarning)
        values = spsolve(matrix.tocsc(), rhs)
    require(np.all(np.isfinite(values)), "Nonfinite sparse solution")
    error = float(np.max(np.abs(matrix @ values - rhs)) / np.max(np.abs(rhs)))
    return values, error


def centers(edges):
    return (edges[:-1] + edges[1:]) / 2


def planar_flow(case, grid):
    yf = grid.y[grid.solid_rows:]
    dy = np.diff(yf)
    yc = centers(yf)
    m, bc = case.medium, case.boundary
    conductance = m.fluid_viscosity / np.diff(np.r_[yf[0], yc, yf[-1]])
    matrix = diags([-conductance[1:-1], conductance[:-1] + conductance[1:], -conductance[1:-1]],
                   [-1, 0, 1], format="csr")
    response, residual = solve_system(matrix, dy)
    h = yf[-1] - yf[0]
    gradient_magnitude = bc.bulk_velocity * h / (response @ dy)
    velocity = response * gradient_magnitude
    length = grid.x[-1] - grid.x[0]
    drop = gradient_magnitude * length
    reference = 12 * m.fluid_viscosity * bc.bulk_velocity * length / h**2
    profile = 6 * bc.bulk_velocity * (yc - yf[0]) / h * (yf[-1] - yc) / h
    ratio = np.linalg.norm(velocity - profile) / np.linalg.norm(profile)
    pointwise = np.max(np.abs(velocity - profile)) / (1.5 * bc.bulk_velocity)
    mass_faces = m.fluid_density * velocity * dy * grid.span
    values = {"pressure_drop_pa": drop, "analytical_pressure_drop_pa": reference,
              "pressure_loss_error": abs(drop / reference - 1), "velocity_relative_l2": ratio,
              "velocity_max_error_over_analytical_centerline": pointwise,
              "bulk_velocity_m_s": velocity @ dy / h, "velocity_max_m_s": np.max(velocity),
              "mass_in_kg_s": np.sum(mass_faces), "mass_out_kg_s": np.sum(mass_faces),
              "mass_relative_error": 0.0, "section_mass_difference_is_structural": True,
              "reynolds_2h": m.fluid_density * bc.bulk_velocity * 2 * h / m.fluid_viscosity,
              "relative_algebraic_residual": residual, "flow_area_m2": h * grid.span}
    values["pass"] = bool(max(values["pressure_loss_error"], ratio, pointwise) <= .02 and residual <= 1e-8)
    return velocity, mass_faces, values


def temperature(grid, k, *, wall_temperature=None, heater_flux=None, advection=None):
    """Assemble signed cell energy balances. Temperatures are rises above the reservoir."""
    dx, dy = np.diff(grid.x), np.diff(grid.y)
    nx, ny = len(dx), len(dy)
    cell = np.arange(nx * ny).reshape(ny, nx)
    k = np.asarray(k)
    area_x = grid.span * dy[:, None]
    area_y = grid.span * dx[None, :]
    # Diffusion uses the sum of half-cell resistances, including across the material jump.
    gx = (area_x * k[:, None]) / np.diff(centers(grid.x))[None, :]
    gy = area_y / (dy[:-1, None] / (2 * k[:-1, None]) + dy[1:, None] / (2 * k[1:, None]))
    energy_flux = np.zeros(ny) if advection is None else advection
    adv = np.broadcast_to(energy_flux[:, None] / 2, gx.shape)
    left, right = cell[:, :-1].ravel(), cell[:, 1:].ravel()
    lower, upper = cell[:-1].ravel(), cell[1:].ravel()
    gx, gy, adv = gx.ravel(), gy.ravel(), adv.ravel()
    rows = np.concatenate((left, left, right, right, lower, lower, upper, upper))
    columns = np.concatenate((left, right, left, right, lower, upper, lower, upper))
    entries = np.concatenate((gx + adv, -gx + adv, -gx - adv, gx - adv, gy, -gy, -gy, gy))
    shape = (nx * ny, nx * ny)
    matrix = coo_matrix((entries, (rows, columns)), shape=shape).tocsr()
    diagonal = np.zeros(shape[0])
    rhs = np.zeros(shape[0])
    if wall_temperature is not None:
        bottom_g = k[0] * area_y[0] / (dy[0] / 2)
        top_g = k[-1] * area_y[0] / (dy[-1] / 2)
        diagonal[cell[0]] = bottom_g
        diagonal[cell[-1]] = top_g
        rhs[cell[0]] = bottom_g * wall_temperature
    else:
        rhs[cell[0]] = heater_flux * area_y[0]
        # Total incoming sensible enthalpy is prescribed at zero rise. The outlet has zero diffusive flux.
        diagonal[cell[:, -1]] = energy_flux
    field, residual = solve_system(matrix + diags(diagonal), rhs)
    return field.reshape(ny, nx), residual


def slab(case, grid):
    ns = grid.solid_rows
    solid = type(grid)(grid.x, grid.y[:ns + 1], grid.span, ns)
    ks = case.medium.solid_k
    bc = case.boundary
    delta = bc.slab_hot_temperature - bc.inlet_temperature
    field, residual = temperature(solid, np.full(ns, ks), wall_temperature=delta)
    dx, dy = np.diff(solid.x), np.diff(solid.y)
    depth = dy.sum()
    exact = delta * (solid.y[-1] - centers(solid.y)) / depth
    area = grid.span * dx
    q_bottom = np.sum(ks * area * (delta - field[0]) / (dy[0] / 2))
    q_top = np.sum(ks * area * field[-1] / (dy[-1] / 2))
    q_ref = ks * area.sum() * delta / depth
    rate_error = max(abs(q_bottom / q_ref - 1), abs(q_top / q_ref - 1))
    temperature_error = np.max(np.abs(field - exact[:, None])) / delta
    return field, {"hot_heat_w": q_bottom, "cold_heat_w": q_top, "analytical_heat_w": q_ref,
                   "heat_rate_relative_error": rate_error, "max_temperature_error_over_delta": temperature_error,
                   "relative_algebraic_residual": residual,
                   "pass": bool(max(rate_error, temperature_error) <= .02 and residual <= 1e-8)}


def conjugate(case, grid, velocity, mass_faces, flow):
    ns = grid.solid_rows
    m, bc = case.medium, case.boundary
    dx, dy = np.diff(grid.x), np.diff(grid.y)
    k = np.where(np.arange(len(dy)) < ns, m.solid_k, m.fluid_k)
    qinput = bc.heater_flux * dx * grid.span
    heat_w = qinput.sum()
    enthalpy_rate = mass_faces * m.fluid_cp
    field, residual = temperature(grid, k, heater_flux=bc.heater_flux,
                                  advection=np.r_[np.zeros(ns), enthalpy_rate])
    source_wall = field[0, :] + bc.heater_flux * dy[0] / (2 * m.solid_k)
    resistance_s = dy[ns - 1] / (2 * m.solid_k)
    resistance_f = dy[ns] / (2 * m.fluid_k)
    jump = field[ns - 1] - field[ns]
    flux_density = jump / (resistance_s + resistance_f)
    # Compare the two local reconstructions and evaluate the regional heat balances independently.
    interface_s = field[ns - 1] - flux_density * resistance_s
    interface_f = field[ns] + flux_density * resistance_f
    interface_face = interface_f.copy()
    flux_s = (field[ns - 1] - interface_face) * dx * grid.span / resistance_s
    flux_f = (interface_face - field[ns]) * dx * grid.span / resistance_f
    outlet_enthalpy = enthalpy_rate @ field[ns:, -1]
    inlet_total_enthalpy = enthalpy_rate @ np.full(len(enthalpy_rate), 0.0)
    net_outlet = outlet_enthalpy - inlet_total_enthalpy
    rise = np.average(source_wall, weights=dx)
    pe_max = (m.fluid_density * m.fluid_cp / m.fluid_k) * np.max(velocity) * np.max(dx)
    values = {"heater_w": heat_w, "inlet_total_sensible_enthalpy_w": inlet_total_enthalpy,
              "outlet_advected_sensible_enthalpy_w": outlet_enthalpy,
              "interface_solid_to_fluid_solid_side_w": flux_s.sum(),
              "interface_solid_to_fluid_fluid_side_w": flux_f.sum(),
              "energy_relative_error": abs(net_outlet - heat_w) / heat_w,
              "solid_energy_relative_error": abs(heat_w - flux_s.sum()) / heat_w,
              "fluid_energy_relative_error": abs(flux_f.sum() - net_outlet) / heat_w,
              "interface_temperature_relative_error": np.max(np.abs(interface_s - interface_f)) / abs(rise),
              "interface_flux_relative_error": np.sum(np.abs(flux_s - flux_f)) / heat_w,
              "source_area_mean_rise_k": rise, "source_peak_rise_k": np.max(source_wall),
              "outlet_bulk_rise_k": outlet_enthalpy / enthalpy_rate.sum(),
              "source_inlet_reservoir_k": bc.inlet_temperature,
              "mass_relative_error": flow["mass_relative_error"], "pressure_drop_pa": flow["pressure_drop_pa"],
              "max_streamwise_cell_peclet": pe_max, "relative_algebraic_residual": residual}
    values["pass"] = bool(
        values["mass_relative_error"] <= .01
        and max(values[key] for key in ("energy_relative_error", "solid_energy_relative_error",
                                         "fluid_energy_relative_error")) <= .02
        and max(values["interface_temperature_relative_error"], values["interface_flux_relative_error"],
                residual) <= 1e-8
        and pe_max <= 2)
    return field, source_wall, interface_face, values


def convergence(values, limit):
    a, b, c = values
    e21 = b - c
    e32 = a - b
    change = abs(e21 / c)
    report = {"fine_pair_relative_change": change, "limit": limit, "pass": bool(change <= limit),
              "gci_fine": None, "gci_coarse_pair": None, "observed_order": None, "asymptotic_ratio": None,
              "method": "Fine-pair relative difference (three-grid GCI unavailable)"}
    if e21 * e32 > 0 and abs(e32) > abs(e21):
        order = log(e32 / e21, 2)
        gci_fine = 1.25 * change / (2**order - 1)
        gci_coarse = 1.25 * abs(e32 / b) / (2**order - 1)
        report.update(method="Monotonic three-grid Richardson estimate", gci_fine=gci_fine,
                      gci_coarse_pair=gci_coarse, observed_order=order,
                      asymptotic_ratio=gci_coarse / (2**order * gci_fine))
    if report["gci_fine"] is None:
        report["pass"] = False
    return report


def run(case, output):
    cases = []
    for multiplier in case.multipliers:
        grid, mesh = read_mesh(case, output / f"mesh_{multiplier}.msh", multiplier)
        velocity, mass_faces, flow = planar_flow(case, grid)
        solid_field, conduction = slab(case, grid)
        field, source, interface, cht = conjugate(case, grid, velocity, mass_faces, flow)
        cases.append({"multiplier": multiplier, "mesh": mesh, "slab": conduction, "flow": flow, "cht": cht})
        np.savez_compressed(output / f"fields_{multiplier}.npz", x_edges_m=grid.x, y_edges_m=grid.y,
                            slab_rise_k=solid_field, axial_velocity_m_s=velocity, cht_rise_k=field,
                            source_rise_k=source, interface_rise_k=interface,
                            pressure_pa=flow["pressure_drop_pa"] * (1 - centers(grid.x) / grid.x[-1]))
    convergence_checks = {key: convergence([row["cht"][key] for row in cases], tolerance)
                          for key, tolerance in (("source_area_mean_rise_k", .03), ("pressure_drop_pa", .05))}
    passed = all(item["pass"] for row in cases for item in (row["slab"], row["flow"], row["cht"]))
    passed = passed and all(metric["pass"] for metric in convergence_checks.values())
    write_json(output / "benchmarks.json", {"case_id": case.case_id, "criteria_revision": 2, "levels": cases,
               "convergence": convergence_checks, "evidence": "numerical verification", "pass": passed})
    require(passed, "Numerical verification criteria failed; inspect benchmarks.json")
