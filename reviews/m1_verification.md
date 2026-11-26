# Independent M1 verification

**Phase 1 · 2026-11-26 · Requirements and verification revision 0.2.** The director authorized baseline 0.2 in the M1 brief. Checks below use [V-10 and the uncertainty rules](../VERIFICATION.md), [SYS-01, SYS-02, and SYS-08](../REQUIREMENTS.md), and the [M0 smoke-test findings](agent_smoke_test.md). The two V-10 closed-form verification limits are 1% relative error each. The expected values were derived and reported before access to the implementation. Phase 2 will compare those values and review the implemented model and outputs.

## Independent references

**Uniform slab.** Integrating Fourier's law across a constant-area slab with insulated sides and fixed surface temperatures gives `Q = k A ΔT/L`. For 205 W/(m K), 0.003 m², 0.006 m and 5 K the expected heat rate is **512.5 W**. Thermal resistance is 0.00975609756 K/W.

**Parallel plates.** For positive pressure-gradient magnitude `G = −dp/dx`, the fully developed axial velocity between stationary walls is `v(y) = G y(h−y)/(2 μ)`. Its gap average is `G h²/(12 μ)`. At `h = 0.003 m`, `μ = 1.85e−5 Pa s`, and bulk speed 2.5 m/s, the expected magnitude is **61.6666667 Pa/m**, or **4.625 Pa** over 0.075 m. The reference uses the full gap and holds the bulk speed fixed.

**Rectangular friction.** Let `h ≤ w` denote cross-section dimensions, `α = h/w`, and `D_h = 2h/(1+α)`. Superpose the infinite-width parabolic profile and a harmonic wall correction that cancels the profile at the two side walls. The correction uses sine modes across the gap and hyperbolic cosine across the width. Integrating the modes over the section gives `u = (G h²/12 μ) B` with `B = 1 − (192 α/π⁵) Σ tanh(nπ/(2α))/n⁵` over odd positive `n`. Using `G = f_D ρu²/(2D_h)` gives `f_D Re = 96/[(1+α)² B]`. With odd modes through 499, at `α = 0.15` the result is 80.16872983 and the pressure drop for the parallel-plate benchmark inputs with finite width is 5.107885902 Pa. At `α = 1` the product is 56.90830754. As `α → 0`, it tends to 96. The corresponding Fanning products are one quarter as large because `G = 4 f_F ρu²/(2D_h)`.

**Thermal limits.** A fin of constant cross section with uniform surrounding-fluid temperature and film coefficient obeys `θʺ = m²θ`, where `m² = h_c p_w/(k_s A_c)` and `θ = T_fin − T_fluid`. For fin height `H`, fixed base excess `θ_b`, and insulated tip, the solution is `θ/θ_b = cosh[m(H−x)]/cosh(mH)`. The base heat divided by the rate of an isothermal fin gives `η = tanh(mH)/(mH)`. The efficiency approaches one at small `mH`, while the heat rate tends to zero as `h_c → 0` with finite fin area. At large `mH`, efficiency scales as `1/(mH)`. An insulated tip is outside the wetted heat transfer area used in this derivation. The exposed base must exclude fin footprints.

For an isothermal exchanger wall, define stream heat capacity rate `C = ṁ c_p` and integrated conductance `UA`. From `C dT = (T_wall−T) d(UA)`, `T_out = T_wall − (T_wall−T_in) exp(−UA/C)` and `Q_core = C (T_wall−T_in) [1−exp(−UA/C)]`. `Q_core/(T_wall−T_in)` tends to `UA` when `UA/C → 0` and to `C` when `UA/C → ∞`. For `UA > 0` and vanishing flow at fixed wall temperature, `T_out` approaches the wall temperature and heat transfer tends to zero. An unheated bypass at inlet temperature mixes by its mass flow. Heater energy conservation requires `P_h = Q_core + Q_parasitic`. Parallel thermal resistances for these paths can be combined only when both paths use the same reference bath temperature. The apparent thermal resistance uses heater terminal power even when some heat bypasses the exchanger.

## Temperature and power guard examples

The illustrative simultaneous guards use 2 K expanded uncertainty on source temperature and rise and 5% on heater power with common coverage factor and independent rise and power errors. With `R = ΔT/P`, first-order propagation gives `U_R = hypot(2/P, 0.05 R)`. Solve `R + U_R = 2.00 K/W` on the branch `R ≤ 2.00 K/W`. At 30 °C inlet the source guard is `P R ≤ 38 K`. These values are analytical screening examples. The actual metrology budget will require evaluated covariance, coverage, and placement effects. [NIST TN 1297, Appendix A](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty)

| Heater power | Resistance guard, K/W | Source guard, K/W | Simultaneous limit, K/W | Power interval at 5%, W |
| --- | ---: | ---: | ---: | ---: |
| 20 W | 1.863325 | 1.900000 | 1.863325 | 19.0–21.0 |
| 22 W | 1.869604 | 1.727273 | 1.727273 | 20.9–23.1 |

At 20 W the resistance guard sets a maximum observed rise of 37.2665 K. At 22 W the source guard sets a 38 K rise limit. The 22 W point is useful as a design stress case. An observed 22 W fails the guarded V-01 interval at 5% expanded uncertainty. At 5% the admissible observed design-power means are 18.9474–20.9524 W.

## Phase 1 review priorities

- **Airflow evidence and pressure convention.** For a manufacturer fan static-pressure curve, recover fan total pressure by adding outlet velocity pressure under the manufacturer's pressure and area convention. A loss model across two stationary room-air reservoirs already includes unrecovered exit kinetic energy. Compare consistent pressure quantities across defined planes. Guard loss, fan-to-core spacing, flow maldistribution, curve digitization, and bypass can shift the result. Require separate estimates of total and core flow. [AMCA 201-23](https://www.amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-201-23.pdf)
- **Thermal boundary and valid domain.** A three-heated-wall shrouded channel with an insulated crown and nonisothermal fins differs from all-wall constant-temperature and constant-flux correlations. State the approximation and test ranking sensitivity. Keep a separate check for developing flow and Reynolds or geometry ranges where the model cannot support a ranking. An algebraic energy residual is a conservation check, with model accuracy contingent on independent physical evidence.
- **Predicted margin and acceptance.** Preserve V-01 and V-02 uncertainty guards and V-14 held-out rules. Label screening predictions and scenario ranges as estimates. Establish a credible independently derived core flow range before thermal validation. Confirm component dimensions, interfaces, tools, metrology, and costs before release. Carry the M0 cutoff sensor placement, time response, and observed protected peak issue to the hazard review.

## Phase 2 · Independent installed-flow and thermal check

Reviewed the [frozen M1 criteria](../analysis/M1_CRITERIA.md), [model](../analysis/model.py), [config](../analysis/config.py), [study](../analysis/study.py), [reference inputs](../analysis/configs/m1_v1.json), [fan curve](../analysis/configs/delta_bfb0512hh-f00_v1.json), and [nominal and scenario results](../results/m1/summary.json). The nominal model, configuration and fan-curve SHA-256 prefixes were `f3c8588408e6`, `610e0bbdddac`, and `b74c5b66d984`, respectively. The review used revision 0.2 with the pre-established 0.1% independent reproduction threshold for flow and source rise, in addition to the phase 1 benchmarks and conservation tolerances.

The independent calculation solved for common branch pressure by nested bisection. Each branch used the original dimensionless development equation with `ell = sqrt(A_channel)`, `Re_ell = ρ U ell / μ` and `L+ = L/(ell Re_ell)`. The Fanning product is `hypot(3.44/sqrt(L+), (f Re_ell)_fd)`. The developed long-duct term can be obtained from the model's rectangular Darcy polynomial, `(f_D Re_Dh)(ell/D_h)²/4`, or from the phase 1 exact rectangular series, `6/(α B)`. Dimensional pressure is `4 (L/ell) f_F ρ U²/2` plus the specified local loss. I independently interpolated the fan data and solved `p_branch + K_common q_face + (K_jet−1) q_jet = p_fan,static`, with `q_face` and `q_jet` velocity pressures. [Muzychka and Yovanovich, Eq. 69](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf)

For the centered patch thermal check, take `z = 0` at the cooled face and `z = d` at the heated face. For each nonzero cosine mode with wavenumber `λ`, the through-thickness solution satisfying the Robin condition at `z=0` is proportional to `cosh(λ z) + β sinh(λ z)`, where `β = h_R/(k_s λ)` and `h_R = G_core/A_base`. Divide its heated-face temperature by its incoming heat flux to obtain the surface impedance `[(1+β)+(1−β)e^(-2λd)]/[k_s λ ((1+β)−(1−β)e^(-2λd))]`. Project the uniform patch onto the normalized cosine modes, then average temperature over the same patch. This squares the normalized projection coefficients. Odd modes cancel by centering. The uniform mode gives `d/(k_s A_base) + 1/G_core` and is already included in the series thermal path. I separately evaluated the inlet-referenced Teertstra coefficient, fin efficiency, interface resistance, and parasitic shunt. [Teertstra et al., Eqs. 12 and 18–19](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf)

| Quantity | Archived nominal | Independent, matched development and 80 modes | Independent, exact rectangle and 160 modes |
| --- | ---: | ---: | ---: |
| Total flow, m³/s | 0.002108084419525 | 0.002108084419525 | 0.002108094856286 |
| Core flow, m³/s | 0.002092150558380 | 0.002092150558379 | 0.002092161944291 |
| Core pressure drop, Pa | 9.47808606658 | 9.47808606657 | 9.47610422551 |
| Total pressure, Pa | 67.15557587812 | 67.15557587812 | 67.15416514100 |
| Core conductance, W/K | 1.51157717668 | 1.51157717668 | 1.51158141383 |
| Extra spreading resistance, K/W | 0.07856110733 | 0.07856110733 | 0.07856327420 |
| Source rise at 20 W, K | 22.07208375900 | 22.07208375901 | 22.07208980261 |

**Pass.** The independent exact-series run changes each m³/s and temperature-rise result by less than 0.00055% relative to the archive. The recorded slab, wide-plate and finite rectangular developed comparisons pass the 1% gate at 0%, 0.000645%, and 0.01655% errors, respectively. In the corrected grid the largest pressure, branch-pressure and continuity residual magnitudes were 2.96e−11 Pa, 5.48e−9 Pa, and 2.16e−19 m³/s. At the reference 20 W case, 19.66891874 W enters the air core, 0.33108126 W enters the parallel parasitic path, and the core uses 61.68% of its air heat-capacity bound. An in-memory rerun of `analysis.study.run_study(load_config('analysis/configs/m1_v1.json'))` regenerated the corrected summary exactly at the reviewed snapshot. All manifest checksums matched their accompanying files. A read-only pytest subset returned 9 passes with eight temporary-file tests deselected. The chief engineer owns the full CLI and pytest reproduction.

**Lower-power comparison.** For the updated inputs with SHA-256 configuration prefix `2024b5435bcb`, the alternative fan list was added and the main model hash and numerical nominal inputs were unchanged. The independent calculation with the BFB0512M-F00 input yielded 0.001443131619 m³/s total, 0.001433423649 m³/s core, and 25.10409912 K rise at 20 W. Each differs by less than 0.0013% from the [archived alternative point](../results/m1/fan_comparison.csv). The manufacturer's 1.20 W nominal and 1.80 W maximum rating are consistent with the input. The manufacturer also publishes minimum shutoff of 6.32 mm water against 11.00 mm nominal, which is lower than the scenario's 0.75 pressure multiplier would imply at shutoff. The scenario illustrates sensitivity, with production tolerances and installation still requiring evidence. [Delta BFB0512M-F00 data sheet](https://www.delta-fan.com/Download/Spec/BFB0512M-F00.pdf)

## Phase 2 findings and disposition

1. **Corrected · ENG-04 / ENG-07, paired adverse geometry.** Initial `screening_row` exports replaced geometry `width_m` and `length_m` with package values, then used the overwritten `width_m` to build the adverse geometry. The reference-matching M1-grid-19 consequently used 74 mm in place of 65 mm and reported 46.5684 K at 20 W. The corrected table has separately named package fields, retains the 65 mm core width, and agrees exactly with the combined reference adverse calculation at 45.6052 K. The geometry-pair regression passed. The [initial malformed grid](../results/m1/superseded_dimension_collision/design_grid.csv) is preserved. The corrected grid retained 36 cases, 32 nominal screened passes and zero combined-adverse passes.
2. **Open · ENG-01 / ENG-05, installed pressure and validation.** The static/total convention is self-consistent under the AMCA interpretation of the Delta chart. At nominal flow the 56.12 Pa outlet velocity pressure is large relative to 11.04 Pa available static pressure. With `K_jet=1` matching it cancels the jet loss exactly. An ideal abrupt area expansion using the assumed outlet and duct areas would instead give `K_jet ≈ (1−A_jet/A_face)² = 0.778`, subject to the velocity assumptions of that model. The studied `K_jet=0.8` case yielded no bracket inside the supplied data. Preserve that unresolved result and qualify the fan test area, transition, face uniformity, inlet/outlet loss references, and fan curve before using an installed airflow interval. The empirical channel development correlation returns an apparent static drop. If an initially uniform velocity profile becomes parabolic at the outlet, the parallel-plate kinetic correction reaches `(54/35−1) ρ U²/2`, about 1.45 Pa at the nominal core speed. Using the apparent static drop as a bulk loss is adequate for preliminary sensitivity, with a consistently defined outlet-mixing and kinetic treatment needed for a more exact total-pressure model. [AMCA 201-23](https://www.amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-201-23.pdf) · [Muzychka and Yovanovich, §§3, 6.1](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf)
3. **Open · V-14, scenario range and centering.** The two solved flow scenarios imply 10.872–13.750 K at 10 W and 21.744–27.499 K at 20 W. For a hypothetical 2 K residual allowance, let `m` be the observed rise and `T = max(4 K, 0.2m)`. The entire error interval fits only where `predicted_high + 2 − T ≤ m ≤ predicted_low − 2 + T`. This gives 11.750–12.872 K at 10 W and 24.583–24.679 K at 20 W for the sampled endpoints. If observations instead equal the nominal predictions, worst absolute errors including 2 K are 4.71 K and 7.43 K, greater than corresponding 4.00 K and 4.41 K tolerances. These are sensitivity examples with an unresolved recovery case and no coverage probability. Freeze independent flow evidence and an actual error budget before claiming thermal validation.
4. **Open · SYS-03 / SYS-06, physical feasibility.** Nominal reference allowances are 119 × 74 × 53.6 mm and $129, increasing to $154 in the paid-shop scenario. The 119 mm estimate leaves 1 mm against the length requirement and the 2.129 mm by 27 mm slots are nominally 12.68 times deeper than wide. The published curve and catalog power screen, the assumed package allowance, and this cost proxy support a plausible concept only. Compare available extrusions or accessible slot tooling, guard and cutoff packaging, actual equipment and local costs before choosing hardware. The measured acceptance, as-built inspection and authorized hazard controls remain future milestones.

No requirements change is warranted by the analytical results. The later readiness checks depend on installed-flow characterization, case/interface information, and feasible stock, tooling, and equipment. The current milestone establishes analytical and software verification with a restricted published comparison using points from the correlation authors' own test. Independent project hardware validation remains open.

## Reproduce the independent exact-series check

Run from the repository root. This standard-library calculation reads the two versioned inputs, uses no project model code, and writes no output files. It uses the nominal nonnegative-jet-demand bracket and the full finite rectangular series rather than the polynomial used by the project model.

```sh
UV_CACHE_DIR="$PWD/.venv/.uv-cache" PYTHONDONTWRITEBYTECODE=1 uv run --offline --no-sync python - <<'PY'
import json
from bisect import bisect_right
from math import exp, fsum, hypot, pi, sin, sqrt, tanh
from pathlib import Path

directory = Path("analysis/configs")
case = json.loads((directory / "m1_v1.json").read_text())
fan = json.loads((directory / case["fan_data"]).read_text())
g, a, s, k = (case[key] for key in ("geometry", "air", "solid", "losses"))
L, W, H, t, N, d, patch_L, patch_W, top, side = (
    g[key] for key in ("length_m", "width_m", "fin_height_m", "fin_thickness_m",
                       "fin_count", "base_thickness_m", "source_length_m",
                       "source_width_m", "tip_gap_m", "side_clearance_m")
)
rho = a["pressure_pa"] / (a["gas_constant_j_kgk"] * case["inlet_k"])
mu, k_air, cp = (a[key] for key in ("viscosity_pa_s", "conductivity_w_mk", "cp_j_kgk"))
k_s = s["conductivity_w_mk"]
gap = (W - N*t)/(N-1)
paths = [(gap,H,N-1,k["channel_local_k"]), (top,W,1,k["bypass_local_k"]),
         (side,H,2,k["bypass_local_k"])]
face = (W+2*side)*(H+top)
fan_q = [q*k["fan_flow_factor"]/60 for q in fan["flow_m3_min"]]
fan_p = [p*9.80665*rho/fan["reference_density_kg_m3"]*k["fan_pressure_factor"]
         for p in fan["pressure_mm_water"]]

def bisect_increasing(function, low, high):
    assert function(low) <= 0 <= function(high)
    for _ in range(54):
        mid = (low+high)/2
        if function(mid) > 0:
            high = mid
        else:
            low = mid
    return (low+high)/2

def static_available(q):
    i = min(max(bisect_right(fan_q,q)-1,0),len(fan_q)-2)
    return fan_p[i] + (fan_p[i+1]-fan_p[i])*(q-fan_q[i])/(fan_q[i+1]-fan_q[i])

def branch_drop(q, path):
    if q == 0:
        return 0.0
    gap, height, count, minor = path
    small, large = sorted((gap,height))
    ell, alpha = sqrt(small*large), small/large
    scale = 1-192*alpha/pi**5*fsum(tanh(n*pi/(2*alpha))/n**5 for n in range(1,501,2))
    U = q/(count*small*large)
    Re = rho*U*ell/mu
    L_plus = L/(ell*Re)
    fanning = hypot(3.44/sqrt(L_plus),6/(alpha*scale))/Re
    return (4*L/ell*fanning+minor)*rho*U**2/2

def flow_at_pressure(p, path):
    high = fan_q[-1]
    while branch_drop(high,path) < p:
        high *= 2
    return bisect_increasing(lambda q: branch_drop(q,path)-p,0,high)

def pressure_residual(p):
    q = sum(flow_at_pressure(p,path) for path in paths)
    # This root search extends the final segment for the bracket sign only.
    # The final solved point is checked against the supplied curve domain.
    jet_p = rho*(q/fan["outlet_area_m2"])**2/2
    return p + k["common_k"]*rho*(q/face)**2/2 + (k["jet_k"]-1)*jet_p - static_available(q)

pressure = bisect_increasing(pressure_residual,0,fan_p[0])
q_core, q_top, q_side = (flow_at_pressure(pressure,path) for path in paths)
q_total = q_core+q_top+q_side
assert fan_q[0] <= q_total <= fan_q[-1]

Pr = cp*mu/k_air
Re_star = rho*(q_core/((N-1)*gap*H))*gap**2/(mu*L)
Nu_short = .664*sqrt(Re_star)*Pr**(1/3)*sqrt(1+3.65/sqrt(Re_star))
Nu_long = Re_star*Pr/2
Nu = (Nu_short**(-3)+Nu_long**(-3))**(-1/3)
fin_area = 2*(N-1)*L*H
h = min(k_air*Nu/gap*s["airside_factor"],rho*q_core*cp/fin_area)
mH = H*sqrt(2*h/(k_s*t))
G = h*fin_area*tanh(mH)/mH

def modal_projection(index, extent, patch_extent):
    if index == 0:
        return 1.0
    x = pi*index*patch_extent/extent
    return sqrt(2)*(-1)**index*sin(x)/x

def spreading_term(i, j):
    wave = 2*pi*sqrt((i/L)**2+(j/W)**2)
    beta = G/(L*W*k_s*wave)
    decay = exp(-2*wave*d)
    Z = ((1+beta)+(1-beta)*decay)/(k_s*wave*((1+beta)-(1-beta)*decay))
    projection = modal_projection(i,L,patch_L)*modal_projection(j,W,patch_W)
    return projection**2*Z/(L*W)

spread = fsum(spreading_term(i,j) for i in range(161) for j in range(161) if i or j)
interface = (s["film_thickness_m"]/s["film_conductivity_w_mk"]+s["dry_contact_m2k_w"])/(patch_L*patch_W)
main = d/(k_s*L*W) + 1/G + s["spreading_factor"]*spread + interface + s["case_to_footprint_k_w"]
rise = 20/(1/main+s["parasitic_w_k"])
print(f"total {q_total:.15f} m³/s, core {q_core:.15f} m³/s, rise {rise:.11f} K")
PY
```
