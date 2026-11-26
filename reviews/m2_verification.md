# M2 independent verification

Review of requirements revision 0.2, V-11, V-12 and V-16, by the verifier. The reviewed benchmark contract is [qualification criteria revision 2](../simulation/m2/M2_CRITERIA.md), with both [nominal](../simulation/m2/configs/coupon_v1.json) and [variant](../simulation/m2/configs/coupon_variant_v1.json) inputs. Section 1 was established independently of the production solver. This is computational verification for the generic coupons.

## 1. Independent references and benchmark review

### Closed-form slab and developed momentum

For constant conductivity, the cross-sectionally uniform solution is `T(y)=T_hot−(T_hot−T_cold)(y+d)/d` in the solid, where `−d≤y≤0`. It satisfies the insulated axial and span boundaries and gives hot and cold heat rates of magnitude `k_s L b (T_hot−T_cold)/d`. For the plates, integrate `μu''=dp/dx` with zero velocity at both walls. Area averaging fixes `u(y)=6U(y/h)(1−y/h)`, `u_max=3U/2` and `Δp=12μUL/h²`. Exact continuity under a developed profile gives `ṁ=ρb h U` at each section. For CHT with the prescribed total incoming sensible enthalpy and zero outlet axial diffusion, the exact rate identities are `Q_heater=q''L b`, `Q_outlet=Q_heater` and `Q_solid→fluid=Q_heater`. Here `Q_outlet` is measured relative to the upstream reservoir temperature.

| Independent reference | Nominal | Variant |
| --- | ---: | ---: |
| Slab heat magnitude, W | 641.28 | 601.20 |
| Developed pressure loss, Pa | 0.004440000000 | 0.004077551020 |
| Centerline speed, m/s | 0.0225 | 0.0225 |
| Mass rate, kg/s | 2.5488 × 10⁻⁶ | 2.9736 × 10⁻⁶ |
| Reynolds number based on full hydraulic diameter `2h` | 11.481081 | 13.394595 |
| CHT power, W | 0.04608 | 0.05760 |
| Exact outlet mixed temperature rise, K | 17.971268 | 19.254930 |

### Correction to inlet specification before production benchmarks

The [original criteria](../simulation/m2/M2_CRITERIA_INITIAL.md) placed a cold fluid Dirichlet inlet next to an adiabatic aluminum end at the exact contact corner. Polar angle `θ=0` lies along the downstream interface, with solid `−π/2<θ<0` and fluid `0<θ<π/2`. Seek a local scalar mode `r^λ f(θ)`. The solid Neumann and fluid Dirichlet conditions give `f_s=A cos[λ(θ+π/2)]` and `f_f=B sin[λ(π/2−θ)]`. Matching temperature and conductive flux gives `tan²(λπ/2)=k_f/k_s`. The smallest positive exponent is 0.00798872 for the benchmark conductivities. Diffusion dominates at the corner and the normal gradient can vary as `r^(λ−1)`, which converges poorly on uniform meshes.

An exploratory finite-element run using the actual nominal case input and this initial boundary gave 0.07612948, 0.08113585 and 0.08615466 K bottom-mean rises on multipliers 1, 2 and 4. The fine-pair change was 5.83% and fine-grid inlet diffusion removed 0.04580447 W of the 0.04608 W input. These are preliminary independent numerical results under the superseded condition. A separate early sensitivity pilot used `L=0.08 m`, `b=0.03 m`, `d=0.005 m`, `h=0.004 m`, `U=0.3 m/s`, `q''=100 W/m²`, and the same properties. The 96×(8+16) and 192×(16+32) Q1 cell grids gave 0.33230 and 0.35190 K bottom mean, a 5.57% finest-normalized change, and approximately 96% of heat escaped at the inlet. The requested production conditions were revised before the native benchmark run. The evaluated thresholds remain revision 0.2.

The new inlet prescribes `−ρ c_p u θ + k_f ∂θ/∂x=0` at `x=0`, where `θ=T−T_reservoir`. The Robin term vanishes at the no-slip wall and is compatible with insulation there. With the independent finite-element method, separate inlet conductive power is about 0.0070 W nominal and is offset by the incoming excess advected sensible enthalpy. This correction also gives a direct exact reference for outlet mixed temperature rise, `Q_heater/(ṁ c_p)`.

### Independent continuum CHT check

I assembled continuous bilinear Q1 elements in the physical two-dimensional rectangles, with shared nodal degrees of freedom across the interface and a different discretization from the production face-based finite volumes. The matrix uses exact Gauss integration of the analytical parabolic velocity, unmodified centered Galerkin advection, two conductivity-weighted diffusion terms, and a positive inlet Robin term in the weak form. The inlet term with basis products is `∫ρ c_p u θ v dy`. The shared nodal temperature enforces perfect thermal contact. The variational formulation enforces the flux condition and natural adiabatic and outlet conditions. Scaling by the physical span recovers watts. The same script can run the original Dirichlet sensitivity.

| Mesh multiplier | Nominal Q1 bottom mean, K | Variant Q1 bottom mean, K |
| ---: | ---: | ---: |
| 1 | 18.18188292 | 19.54859824 |
| 2 | 18.18314759 | 19.54978574 |
| 4 | 18.18346477 | 19.55008347 |
| 8 | 18.18354421 | 19.55015806 |

Fine Q1 source peaks are 18.20667151 K nominal and 19.57655331 K variant. Integrated outlet enthalpies are 0.04608000022 W and 0.05760000042 W. Independent spatial changes from Q1 multiplier 4 to 8 are 0.00007944 K nominal and 0.00007459 K variant. These are numerical comparison references for the restricted geometry and BCs, distinct from the analytical slab, momentum and global energy references. Verification is strengthened by matching results from methods with different discretization errors. [NASA verification assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html)

## 2. Review of generated artifacts

### V-11 · CAD, STEP and drawing

**Pass for both qualification coupons.** I reopened all ten generated STEP files using OCCT's `STEPControl_Reader`, without Build123d or production CAD checks. OCCT identified the STEP representation length unit as millimetres. Every expected solid was present, its shell was closed and `BRepCheck_Analyzer` accepted it. The bounds below were exact at reported precision. The physical assemblies place the base and cover at the drawing's specified gap, and the computational assemblies place the fluid against the base at `y=0` across the full footprint.

| Case | Length / span / gap / base / cover, mm | Solid / fluid / cover, mm³ |
| --- | --- | --- |
| Nominal | 48 / 24 / 6 / 3 / 2 | 3,456 / 6,912 / 2,304 |
| Variant | 60 / 24 / 7 / 4 / 2 | 5,760 / 10,080 / 2,880 |

I rendered both drawings and checked front, top, right and isometric geometry, title, revision, millimetres and the illustrative 6061-T6 callout. Each is a single landscape A4 vector page with no raster image objects. From the actual PDF line coordinates, the nominal top, front and right view extents are 48×24, 48×11 and 24×11 mm. The variant extents are 60×24, 60×13 and 24×13 mm. Coordinate agreement is within 0.0001 mm in PDF page space at the stated 1:1 orthographic scale. The early isometric camera error and projection handedness were corrected before the audited production runs. A subsequent lettering-only correction moved the 2 mm cover label clear of its long extension line. The initial independently replayed sheets and the lettering revision are tracked below. The drawings identify their demonstration status and reserve finish and tolerances for release. The rectangular drawing templates require a general visible-edge path and release inspection for more complex part geometry.

### V-12 · Mesh and numerical benchmarks

**Pass on both inputs, on all three refinement levels.** I parsed the exported ASCII MSH 4.1 records directly without Gmsh or the production mesh reader. In the resulting node-tag and element table, each interface quad had identical node tags on the shared face of one solid and one fluid hex. Exterior physical quads each had one owner, both region labels matched their locations relative to `y=0`, and physical-face groups covered the boundary completely. The cells were axis-aligned right-angle hexahedra with positive signed volumes. This independently gives a normalized Jacobian of 1 at the cell corners. Recovered regions had volumes of 3.456/6.912 cm³ nominal and 5.760/10.080 cm³ variant. Interface areas were 1,152 and 1,440 mm², respectively. All boundary areas matched the logged values and the analytic rectangle areas. The largest aspect ratios by level were 48, 96 and 192, caused by the single symmetry-span cell. The planar model contains no span gradients. The independently read mesh centers match the exported solver-grid axes on all six grids. Swapping the inlet and outlet names in a copy of the nominal coarse file caused an explicit production import rejection with `Physical face label and owner mismatch`.

For the linear half-cell wall flux stencil on a uniform flow mesh with `N` cells across the gap, a unit-gradient solution is the exact cell-center parabola plus a constant `G Δy²/(8μ)`. The midpoint average of the exact parabola also introduces a factor `1+1/(2N²)` in its mean. Applying the prescribed bulk-flow scale therefore gives `Δp_num=Δp_closed/(1+2/N²)` and `u_i/U=[6η_i(1−η_i)+1.5/N²]/(1+2/N²)`. The exported field velocities and pressure matched these independently derived discrete values. The largest velocity difference from this discrete check was 1.3×10⁻¹⁶ m/s. I recovered the exact linear slab field at all exported solid cell centers, with hot and cold heat rates within 7.4×10⁻¹⁵ relative of the analytical result across the two cases.

| Quantity | Nominal | Variant |
| --- | ---: | ---: |
| Hex cells, coarse / medium / fine | 576 / 2,304 / 9,216 | 880 / 3,520 / 14,080 |
| Shared interface quads, coarse / medium / fine | 32 / 64 / 128 | 40 / 80 / 160 |
| Worst analytical pressure loss error | 1.36986% | 1.01010% |
| Worst analytical profile relative L2 error | 0.63436% | 0.46899% |
| Worst analytical profile point error / analytic peak | 0.67542% | 0.49990% |
| Fine CHT pressure drop, Pa | 0.004436149176 | 0.004074952199 |
| Fine CHT bottom mean rise, K | 18.183801486 | 19.550363476 |
| Fine outlet heat independently recovered, W | 0.046080000002 | 0.057600000016 |
| Fine interface heat independently recovered, W | 0.046080000002 | 0.057600000016 |
| FVM minus independent fine Q1 bottom mean, K | 0.00025728 | 0.00020541 |
| FVM vs. interpolated Q1 domain RMS / max discrepancy, K | 0.00124 / 0.01639 | 0.00100 / 0.01549 |
| Source-rise fine-pair change / fine GCI | 0.003813% / 0.001583% | 0.002776% / 0.001152% |
| Pressure-loss fine-pair change / fine GCI | 0.259516% / 0.110015% | 0.190840% / 0.080533% |

I recovered exit enthalpy by integrating the exported velocity and outlet temperature with span and local mesh thickness, interface heat by independent normal heat reconstruction from the exported adjacent cell values and their half-cell thermal resistances, and bottom temperature by area weighting with the prescribed heater-face gradient. The largest reported global relative energy imbalance was 2.82×10⁻¹⁰. The highest normalized direct-solve residual was 1.90×10⁻⁹. The highest coarse streamwise cell Péclet number was 1.508. The pairwise interface temperature and flux assertions are checks on the one reconstructed face law. The independent Q1 comparison supplies a separate numerical accuracy check for the temperature field. Section mass balance is exact for the model's prescribed fully developed axial profile. The direct solve makes the iterative 200-step condition inapplicable.

I recomputed the observed order and GCI from the extracted outputs. Source-rise orders were 2.0038 and 2.0048, and pressure-loss orders were 1.9814 and 1.9863. The inferred source uncertainty scales of about 0.000288 K and 0.000225 K are consistent with the method-to-method difference. With equal refinement ratios and an order fitted to the same three differences, the reported asymptotic ratio is nearly fixed by algebra. The monotonic series, expected discretization order and independent solution support the reported grid uncertainty for these two cases. The pressure extrapolation has the further independent continuum check above. [NASA grid convergence guidance](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

### V-16 · Provenance, replay and recovery

Both production manifests matched the actual configuration copy, recorded inputs, source and criteria, every stage artifact hash and each stage log. I ran the CLI independently from the repository root in the isolated M2 environment for both configurations. Each regenerated all 21 stage artifacts byte-for-byte against the initial production manifests. The nominal and variant replay stage elapsed sums were 4.719 and 4.474 s. Their highest sampled group RSS values were 426.9 and 430.5 MB. After the lettering revision, I compared all regenerated production artifacts with those independent replays. The only changed output was the drawing PDF in each case. I rendered both revised drawings and confirmed a clear space between the 2 mm numeral and the extension line. Both final manifests matched the source and current stage output and log hashes.

```sh
.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_v1.json .m2-work/independent/replay-nominal
.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_variant_v1.json .m2-work/independent/replay-variant
```

I independently reviewed the live recovery records and matched their logs to the manifest hashes. The invalid configuration produced just the explicit invalid-input state and had no CAD attempts. The final controlled stage stopped in 1.049 s following the configured one-second timeout and reported the subprocess group empty. I checked the actual worker PID and sampled the stored heartbeat twice. The PID was gone and the heartbeat was unchanged. Editing the prior CAD artifact provoked an explicit refusal, and the run resumed once the exact CAD artifact was restored. CAD was reused and all 21 resumed artifact hashes matched the final nominal manifest, including the corrected drawing. [Recovery evidence](../results/m2/automation/recovery.json)

The first controller attempt revealed that the sandbox rejects system-wide process listings. The revised macOS controller successfully measures the specific process group through Darwin's `libproc`. It also handles files that vanish between disk scan and metadata access and binds validation, original-input copy and configuration hash to the same input bytes. The first manifest command could invoke the M1 environment because both environments use the same underlying interpreter. The direct M2 interpreter command above is the one verified here.

The current scope covers closed-form slab and parallel-plate physics and constant-property CHT with prescribed developed momentum and perfect thermal contact. General entrance momentum, lateral bypass, plenum flow, and release geometry remain qualification work for M3. Fusion was outside the independent runtime checks. General CFD and as-built thermal validation remain open.

## Reproduce the independent continuum runs

Run from the repository root. This reads the versioned inputs, imports no production benchmark code, and writes no output files.

```sh
env UV_CACHE_DIR="$PWD/.venv/.uv-cache" PYTHONDONTWRITEBYTECODE=1 \
  OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
  uv run --offline --no-sync python - <<'PY'
import numpy as np
from scipy.sparse import coo_matrix, kron
from scipy.sparse.linalg import spsolve
from numpy.polynomial.legendre import leggauss

def finite_element_reference(L, b, ds, h, ks, kf, rho, cp, U, q, nx, ns, nf, inlet):
    """Temperature excess on continuous Q1 elements, solid y in [-ds, 0]."""
    x = np.linspace(0, L, nx + 1)
    y = np.r_[np.linspace(-ds, 0, ns + 1), np.linspace(0, h, nf + 1)[1:]]
    xi, wi = leggauss(3)
    basis = np.array([(1 - xi) / 2, (1 + xi) / 2])
    derivative = np.array([-1., 1.])
    rows_x, cols_x, rows_y, cols_y = [], [], [], []
    stiffness_x, mass_x, conv_x = [], [], []
    stiffness_y, mass_y, vel_mass_y = [], [], []
    heater = np.zeros(nx + 1)
    for i, dx in enumerate(np.diff(x)):
        rows_x.extend([i, i, i + 1, i + 1])
        cols_x.extend([i, i + 1, i, i + 1])
        stiffness_x.extend((np.outer(derivative, derivative) / dx).ravel())
        mass_x.extend((basis @ np.diag(wi * dx / 2) @ basis.T).ravel())
        conv_x.extend((np.outer(basis @ (wi / 2), derivative)).ravel())
        heater[i:i + 2] += q * dx / 2
    for j, dy in enumerate(np.diff(y)):
        rows_y.extend([j, j, j + 1, j + 1])
        cols_y.extend([j, j + 1, j, j + 1])
        conductivity = ks if j < ns else kf
        stiffness_y.extend((conductivity * np.outer(derivative, derivative) / dy).ravel())
        weight = wi * dy / 2
        mass_y.extend((basis @ np.diag(conductivity * weight) @ basis.T).ravel())
        eta = (y[j] + dy * (xi + 1) / 2) / h
        velocity = 0 if j < ns else 6 * U * eta * (1 - eta)
        vel_mass_y.extend((basis @ np.diag(rho * cp * velocity * weight) @ basis.T).ravel())
    def matrix(values, rows, cols, n):
        return coo_matrix((values, (rows, cols)), shape=(n, n)).tocsr()
    kx, mx, cx = (matrix(v, rows_x, cols_x, x.size) for v in (stiffness_x, mass_x, conv_x))
    ky, my, uy = (matrix(v, rows_y, cols_y, y.size) for v in (stiffness_y, mass_y, vel_mass_y))
    a = kron(kx, my) + kron(mx, ky) + kron(cx, uy)
    a = a.tocsr()
    if inlet == "total":
        left = coo_matrix(([1.], ([0], [0])), shape=(x.size, x.size)).tocsr()
        a += kron(left, uy)
    f = np.zeros((x.size, y.size))
    f[:, 0] = heater
    unknown = np.arange(f.size)
    if inlet == "dirichlet":
        unknown = unknown[~np.isin(unknown, np.arange(ns, y.size))]
    t = np.zeros(f.size)
    t[unknown] = spsolve(a[unknown, :][:, unknown], f.ravel()[unknown])
    reaction = (a @ t).reshape(f.shape) - f
    t = t.reshape(f.shape)
    mean_bottom = np.trapezoid(t[:, 0], x) / L
    max_bottom = t[:, 0].max()
    q_out = b * (uy @ t[-1]).sum()
    q_back = -b * reaction[0, ns:].sum() if inlet == "dirichlet" else b * (uy @ t[0]).sum()
    return mean_bottom, max_bottom, q_out, q_back, np.max(np.abs(reaction.ravel()[unknown]))

import json
from pathlib import Path
directory = Path("simulation/m2/configs")
for filename in ("coupon_v1.json", "coupon_variant_v1.json"):
    path = directory / filename
    case = json.loads(path.read_text())
    g,a,b = [case[k] for k in ('geometry_m','medium_si','boundary_si')]
    L, span, ds, h = g['length'],g['span'],g['base'],g['gap']
    ks,kf,rho,cp,mu = [a[k] for k in ('solid_k','fluid_k','fluid_density','fluid_cp','fluid_viscosity')]
    U,q = b['bulk_velocity'],b['heater_flux']
    nx,nf,ns = case['coarse_cells_x_fluid_solid']
    print(case['case_id'], 'slab_W',ks*L*span*(b["slab_hot_temperature"]-b["inlet_temperature"])/ds,
          'Pa',12*mu*U*L/h**2, 'heat_W',q*L*span, 'mdot',rho*span*h*U,
          'ucenter',1.5*U,'Re',rho*U*2*h/mu, 'lambda',2/np.pi*np.arctan(np.sqrt(kf/ks)))
    for inlet_mode, multipliers in [('dirichlet',[1,2,4]),('total',[1,2,4,8])]:
        for m in multipliers:
            summary=finite_element_reference(L,span,ds,h,ks,kf,rho,cp,U,q,nx*m,ns*m,nf*m,inlet_mode)
            print(inlet_mode,m,[float(value) for value in summary])

for count in (48, 96, 192):
    pilot = finite_element_reference(
        .08, .03, .005, .004, 167, .0263, 1.18, 1006, .3, 100,
        count, count // 12, count // 6, "dirichlet",
    )
    print("original inlet sensitivity pilot", count, [float(value) for value in pilot])
PY
```

