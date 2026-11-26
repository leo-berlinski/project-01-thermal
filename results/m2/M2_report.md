# From solid models to verified heat transfer
PROJECT 01  /  MILESTONE M2  /  REQUIREMENTS REVISION 0.2

## The native toolchain passed the generic qualification
Two parameter sets regenerated solids, physical and computational assemblies, dimensioned drawings, matched solid and air meshes, and three numerical benchmarks from the command line on an Apple M3. All frozen slab, fully developed laminar flow, and conjugate heat transfer criteria passed. The independent verifier inspected the generated STEP, PDF, mesh and field files and compared heat transfer with a separate finite-element solution.

| Fine-grid result | Nominal coupon | Variant |
| --- | ---: | ---: |
| Solid slab heat rate (W) | 641.28 | 601.20 |
| Developed pressure loss (mPa) | 4.436149 | 4.074952 |
| Developed pressure loss error (%) | 0.0867 | 0.0637 |
| CHT heated-face mean rise (K) | 18.183801 | 19.550363 |
| Solid + fluid cells | 9,216 | 14,080 |

![Generated engineering figure](nominal/cad.png)
> Figure 1. Axonometric illustration from the native CAD solid bounds. The cover sits above the base, with its fixture omitted.

Results are numerical verification of an idealized planar model. The 20 W module objective, physical acceptance criteria and hardware uncertainties carry forward from M1. The coupon has milliwatt-scale heating and poses no inference about the thermal performance of the eventual module.

---

# Geometry, drawings and mesh transfer
PROJECT 01  /  CAD AND MESH

The nominal length, span, gap and base thickness are 48, 24, 6 and 3 mm. The variant changes length, gap and base to 60, 7 and 4 mm. The cover is a 2 mm plate. Its position defines the upper wall, modeled as adiabatic. The computational assembly uses the base and air volume. The physical assembly uses the base and cover.

Build123d created and reimported three component and two assembly STEP files per variant. Checks compared body count, closed valid shells, bounds, placement and volume in millimeters. The model drives the vector sheet. Its A4 orthographic views are 1:1 at actual print size and the title block records the revision and units. Fixture details, finishes and tolerances remain release work.

[Generated vector drawing](nominal/coupon_drawing.pdf)
> Figure 2. Generated nominal drawing reduced to fit this report. Use the standalone vector PDF for scale.

Gmsh imported the component STEP with an explicit metre target and imprinted the common surface. The MSH 4.1 adapter reads all hex and named quad connectivity, checks ownership, coverage, region volume, patch area and coordinates, then derives the actual solver grid. The face pairing uses shared nodes. No independent remeshing occurs in the solver.

![Generated engineering figure](nominal/mesh.png)
> Figure 3. Coarse planar section of the actual nominal mesh. A single 24 mm span cell represents spanwise symmetry. Both fine-grid maximum aspect ratios are 192 with minimum scaled Jacobian 1.00000000. The high aspect ratio is a consequence of the symmetry extrusion.

---

# Equations and discrete boundary conditions
PROJECT 01  /  NUMERICAL METHODS

| Model input | Value or condition |
| --- | --- |
| Constant air properties | Density 1.18 kg/m³, viscosity 1.85 × 10⁻⁵ Pa·s, cp 1006 J/(kg·K), conductivity 0.0263 W/(m·K) |
| Coupon conductivity | 167 W/(m·K), illustrative aluminum |
| Momentum and CHT | Bulk velocity 0.015 m/s, inlet reservoir 293.15 K, uniform heater flux 40 W/m² |
| Slab boundary | 303.15 K bottom, 293.15 K top, insulated ends and span faces |

## Steady diffusion and fully developed momentum

Compute the slab temperature from cell energy balances for ∇·(k∇T) = 0. The reference is linear through the thickness and the analytical heat magnitude is kA ΔT/d. Heat is independently extracted at both prescribed-temperature faces.

For flow, solve μ d²u/dy² = dp/dx across the full gap h with no slip. A unit pressure-gradient solve gives a velocity response, then scale it to the prescribed mean U to recover Δp. The analytical values are u/U = 6(y/h)(1 − y/h) and Δp = 12μUL/h². Reynolds numbers based on 2h are 11.48 and 13.39. The developed invariant profile makes the inlet and outlet mass rates identical in the model.

## Coupled finite volumes

In the fluid, ρ cp u ∂T/∂x = ∇·(kf∇T). In the solid, ∇·(ks∇T) = 0. Keep axial diffusion in both regions. Evaluate face conduction with a series of two half-cell resistances. Across the interface this gives Gf = Af / (δs/ks + δf/kf). Use a centered temperature for internal advective flux and use the adjacent cell temperature at the advective outlet. Limit coarse axial cell Péclet number to two. Values are at most 1.508 on the evaluated meshes.

The fluid top, solid ends and span are adiabatic or symmetry boundaries. At x = 0, enforce zero net flux of sensible enthalpy relative to the reservoir temperature θ = T − Tres. Thus −ρ cp u θ + kf ∂θ/∂x = 0. At the outlet, set diffusive heat flux to zero. The external heated-surface temperature adds qʺ δs/ks to the bottom cell rise. Perfect contact imposes continuous face temperature and conductive flux.

SciPy sparse direct solves produce a normalized residual and engineering flux balances. The direct method requires no iteration history. The equations omit cross-flow, buoyancy, turbulence and temperature-dependent properties under the frozen verification assumptions. The pressure solution is an independent planar momentum benchmark and supplies the velocity for thermal transport.

---

# Analytical benchmarks and refinement
PROJECT 01  /  V-12 NUMERICAL VERIFICATION

![Generated engineering figure](nominal/profiles.png)
> Figure 4. Nominal fine-grid slab center temperatures and channel velocity against independent analytical curves. Computed values are cell-center quantities.

| Case and level | Cells | Δp (mPa) | Heated-face mean (K) |
| --- | ---: | ---: | ---: |
| Nominal / Coarse | 576 | 4.379178 | 18.187276 |
| Nominal / Medium | 2,304 | 4.424637 | 18.184495 |
| Nominal / Fine | 9,216 | 4.436149 | 18.183801 |
| Variant / Coarse | 880 | 4.036364 | 19.553085 |
| Variant / Medium | 3,520 | 4.067176 | 19.550906 |
| Variant / Fine | 14,080 | 4.074952 | 19.550363 |

The analytic slab heat rates are 641.28 W and 601.20 W. Across all levels, the maximum rate error was 7.33e-15, and the maximum temperature error normalized by the imposed difference was 5.60e-15. The maximum pressure error was 1.3699% and maximum profile L2 error was 0.6344%. The benchmark limits are 2%.

![Generated engineering figure](nominal/convergence.png)
> Figure 5. Nominal spatial refinement with streamwise and wall-normal ratios both equal to two. Span is fixed under symmetry.

---

# Conjugate heat transfer checks
PROJECT 01  /  CONSERVATION AND UNCERTAINTY

![Generated engineering figure](nominal/thermal.png)
> Figure 6. Fine nominal temperature contours and heated-surface and paired interface traces. The dashed white line marks the material interface. Surface and interface traces are close because the base conductivity is high.

| Fine-grid or worst-case verification metric | Nominal | Variant | Gate |
| --- | ---: | ---: | ---: |
| Heater and outlet sensible power (W) | 0.04608 / 0.04608 | 0.05760 / 0.05760 | Balance |
| Worst global relative energy imbalance | 1.13e-10 | 2.82e-10 | ≤0.02 |
| Worst reconstructed interface flux imbalance | 5.53e-11 | 5.69e-11 | ≤1 × 10⁻⁸ |
| Source rise fine-pair change (%) | 0.00381 | 0.00278 | ≤3 |
| Pressure loss fine-pair change (%) | 0.2595 | 0.1908 | ≤5 |
| Fine-grid GCI for source / pressure (%) | 0.00158 / 0.1100 | 0.00115 / 0.0805 | Reported |
| FVM versus independent Q1 source rise (K) | 0.000257 | 0.000205 | Diagnostic |

The outlet bulk rises are 17.971268 K and 19.254930 K, matching the analytical heater-power to heat-capacity-rate ratios. The source and pressure convergence orders are 2.004 and 1.981 (nominal) and 2.005 and 1.986 (variant). The three-grid GCI uses a 1.25 safety factor and the fitted order. The reported asymptotic ratio uses the same three values and provides limited corroboration. The Q1 finite-element comparison supplies a different discretization. Paired fluxes reconstructed from a shared face law check implementation, while the global heat balance and independent finite elements provide complementary checks.

---

# Reproduction and recovery
PROJECT 01  /  ENG-07 AUTOMATION

| Stage | Artifact or observed result |
| --- | --- |
| CAD | build123d 0.13.0 / OCP 8.0.1.1.0 and ReportLab 4.5.1. STEP and vector PDF. |
| Mesh and import | Gmsh 4.15.2 with the OpenCascade importer and MSH 4.1 connectivity. |
| Solver and graphics | Python 3.12.16, SciPy 1.18.1, NumPy 2.5.5 and Matplotlib 3.11.2. |
| Native elapsed time | 5.04 s nominal and 4.80 s variant, sum of supervised stages. |
| Peak sampled process-group memory | 407 MiB nominal and 409 MiB variant. |
| Stored evidence per case | 2.67 MiB nominal and 4.08 MiB variant, including logs and manifests. |

The existing M1 environment and lock are preserved. The separate M2 lock pins hashes for the native dependencies. Installation uses repository-local uv paths and wheels. Each case manifest hashes input bytes, source, tools, stage results and logs. STEP and drawings use stable metadata. The independent CLI replay compared all stage artifact hashes for both parameters. The tests reject swapped boundary names, CAD-to-mesh geometry mismatches and nonmonotonic refinement.

`.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_v1.json .m2-work/replay/nominal`
`.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_variant_v1.json .m2-work/replay/variant`

The one-second timeout fixture spawns a heartbeat worker in the supervised process group. The cancellation record and unchanged heartbeat confirm exit. An altered STEP then causes resume refusal. Restoring the checkpoint allows the later stages to complete with the same nominal hashes. A separate invalid gap terminates before CAD. Time and output limits apply across retries, and completed outputs are rehashed before reuse.

Two implementation pilots informed recovery. Loading native CAD and Gmsh in one interpreter was followed by a segmentation fault. Separate stage processes worked. The sandbox denied system-wide process listing, while targeted macOS process-group enumeration permitted cancellation and sampling. The retained M2 record gives the commands, dispositions and per-stage evidence.

---

# Decision plan for M3
PROJECT 01  /  20 W DESIGN OBJECTIVE RETAINED

M1 predicts a nominal 52.07 °C heater case at 20 W and 30 °C inlet. Its combined adverse result reaches 75.61 °C. The lower-power blower remains a comparator. Proceed with installed-flow evidence and manufacturable options before freezing the module architecture or geometry.

| Open decision | M3 action and evidence |
| --- | --- |
| Fan near free delivery | The nominal 2.108 L/s estimate is 97.3% of the nominal free-air endpoint. Preserve out-of-curve cases. Confirm catalog interpretation and propagate graph-reading and part variation. |
| Static and total pressure | The modeled 11.04 Pa static contribution is small beside 56.12 Pa outlet velocity pressure. Define consistent pressure planes and compare area and mass-weighted values. Measure or independently bound flow before using temperature data for V-14. |
| Plenum and bypass | The estimated jet Re is about 8,905 while the M1 fin-channel Re is about 532. Check jet profile, plenum length and guard effects. Refine the mixing and tip/side clearance regions and report flow splits and relative channel maldistribution. |
| Heater and interface | Identify the actual heater datum, footprint, clamping and interface materials. Carry contact and case-to-footprint resistance separately. Bound them independently of held-out tests. |
| Robustness | Screen fan curve, contact, inlet, clearance and fabrication variations together. Carry failed and unbracketed samples. Compare the nominal result and adverse margin with one manufacturable alternative. |
| Fabrication and envelope | M1 slots have an estimated depth-to-gap ratio of 12.68, with roughly 1 mm nominal package-length margin. Compare stock extrusion, shallower/wider slots or simpler assembly. Confirm tooling, stock, service access and guard allowance before release. |
| Metrology and cost | Confirm current-limited supply, usable references, paired temperature probes and heater-terminal voltage/current measurement. Resolve V-08 uncertainty and independent airflow evidence. Maintain the under-USD 150 cap with contingency. M1 estimated USD 129 with shop access and USD 154 with a USD 25 charge. |

The native momentum solver is for a planar, fully developed velocity field. General CFD is needed for these geometry decisions. Start with verified developing-channel pressure and shrouded cross-section bypass references, then compare with published pressure-tap data only if the matched geometry and mesh fit the compute envelope.

---

# Scope, references and tool approval
PROJECT 01  /  TRANSFER TO THE NEXT GATE

Qualified today are two CAD/drawing variants, STEP round-trip, the conformal Gmsh handoff, the planar direct solver and reproducible post-processing. Production V-12 claims apply to these benchmark equations and boundary conditions. M3 design CFD, Fusion import on the local account, CAM and physical evidence are open.

The proposed general CFD path is Multipass 1.17.2 on macOS with Ubuntu 24.04 LTS ARM64 and OpenFOAM Foundation v14 package 20261008, initially headless. The proposal requests two vCPUs, 4 GiB guest memory and a 5 GiB virtual disk, with checks against 6 GiB aggregate environment/VM growth and 20 GiB free host space. The specialist record gives official sources, checksum, exact installation and verification commands. Provisioning requires separate director approval.

[1] build123d 0.13.0, [STEP import and export](https://build123d.readthedocs.io/en/stable/import_export.html). Gmsh, [reference manual](https://gmsh.info/doc/texinfo/gmsh.html).

[2] NASA NPARC, [verification assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html) and [spatial grid convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html). P. V. Danckwerts, “Continuous flow systems: Distribution of residence times,” [Chemical Engineering Science 2(1), 1–13 (1953)](https://www.sciencedirect.com/science/article/abs/pii/0009250953800011), DOI 10.1016/0009-2509(53)80001-1.

[3] Muzychka and Yovanovich, [developing duct pressure loss](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf). Miyoshi et al., [shrouded fin arrays](https://doi.org/10.1017/jfm.2024.505). Hossain et al., [plate-fin bypass comparison](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl07-8.pdf).

[4] OpenFOAM Foundation, [macOS v14 guidance](https://openfoam.org/download/14-macos/) and [official patch releases](https://openfoam.org/news/v14-patch/). Canonical, [Multipass v1.17.2 release](https://github.com/canonical/multipass/releases/tag/v1.17.2).

[5] Autodesk, [supported Fusion file formats](https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/TPD-SUPPORTED-FILE-FORMATS.htm) and [opening designs](https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/ASM-OPEN-FUSION-DESIGN.htm). The shop handoff uses STEP with an in-app import and inspection step. Feature history remains in the Python source.

## Repository evidence

The checked-in M2 index links the fixed criteria, original inlet finding, native version lock, configuration and code, MSH and field data, QA and recovery logs, independent review and approval proposal. Scientific quantities in this milestone are analytical or numerical. Candidate hardware assumptions and shop allowances retain their M1 evidence classification.
