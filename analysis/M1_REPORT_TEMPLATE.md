# First-principles engineering of a ducted cooling module
PROJECT 01  /  MILESTONE M1  /  REQUIREMENTS REVISION 0.2

## Feasibility at 20 W

A 12 V blower and a shrouded aluminum plate-fin exchanger make the 20 W benchtop concept plausible. At a 30 °C exchanger inlet, the reference model predicts a **{{source20}} °C heater case**, **{{rise20}} K rise** and **{{r20}} K/W apparent resistance**. The illustrative measurement guard leaves **{{guard20}} K** of limiting margin. Combining adverse interface, heat transfer, fan and clearance assumptions raises the case temperature to **{{adverse_source}} °C** and exceeds the resistance limit. Installed airflow and interface quality need firmer evidence before selecting components or committing to a fabrication route.

| Reference calculation | Model result |
| --- | --- |
| Total / through-fin flow | {{qtotal}} / {{qcore}} L/s |
| Static pressure rise / fin branch drop | {{pstatic}} / {{pcore}} Pa |
| Case temperature at 10 / 20 / 22 W, inlet 30 °C | {{source10}} / {{source20}} / {{source22}} °C |
| Approximate package and exchanger mass | {{package}} mm / {{mass}} g |
| Cost allowance with available shop / USD 25 shop charge | USD {{cost}} / {{paid}} |

The physical concept uses one heater, one replaceable thermal interface and one enclosed air path. The second objective is a reusable autonomous engineering method. M1 delivers a versioned analytical model, deterministic command, tests, independent specialist evidence, machine-readable results, and this report. Hardware acceptance and held-out comparison require their respective later gates.

Twenty watts is the nominal design point and 10 W is the lower characterization point. The 22 W calculation probes design headroom at the upper engineering corner. With the assumed 5% expanded power uncertainty, a measured value of 22 W would exceed the guarded V-01 power window. At 30 °C inlet, the planning guards limit apparent resistance to 1.863 K/W at 20 W and 1.727 K/W at the separate 22 W stress corner. These use independent, similarly expanded rise and power terms. The actual instrument and placement budget is open.

**Evidence basis** · Published correlations and manufacturer data inform the model. Temperatures, flows and pressure drops in this report are analytical predictions unless attributed to source experiments. Installed losses, clearances, contact and pricing allowances are engineering assumptions. There are no project bench observations.

--- PAGE ---

# Heat paths and fin performance

## Heater case to inlet air

A temperature node represents the future heater-case probe datum. A separate patch represents the heater footprint. The exchanger air inlet is the thermal reference. If a push blower warms the inlet, the bench datum must capture that temperature. The model takes it as a boundary condition. A centered 40 × 19 mm footprint, a nominal case offset and the 6061-T6 exchanger are design assumptions.

Fourier conduction through a uniform slab gives Q = k A ΔT/t and R = t/(k A). The joint splits the film and contact resistance in series. With a uniform footprint, Rjoint = (tfilm/kfilm + r″contact)/As. The case-to-footprint term captures conduction from the probe datum to the patch. The base contribution separates the slab term from spreading. Parallel conductance Gp accounts for paths to the room such as mounting, surface losses and leads. It treats ambient and inlet temperatures as equal and omits recirculation.

EQUATION Rmain = Rcase + Rjoint + Rbase + Rspread + 1/Gcore
EQUATION Rθ = 1/(1/Rmain + Gp), ΔTsource = Ph Rθ
EQUATION Qcore = ΔTsource/Rmain, Qp = Gp ΔTsource
EQUATION Tcore,out = Tin + Qcore/(ρ V̇core cp)

At 20 W, the series contributions are {{rcase}}, {{rjoint}}, {{rbase}}, {{rspread}} and {{rcore}} K/W. The apparent resistance includes {{qp}} W of modeled parasitic heat. The predicted bulk fin-channel outlet is {{tout}} °C before mixing with bypass. Air-side calorimetry needs representative temperatures, independently constrained mass flow, and allowance for other heat paths.

## Developing convection and fin efficiency

Let gap be b, fin height H, plate length L and bulk channel velocity u. The modified Reynolds and Prandtl numbers are Re* = ρ u b²/(μ L) and Pr = μ cp/ka. Teertstra et al. [1] combine the warmed-channel limit and a developing-flow asymptote for nominally isothermal walls. Using Q = h A (Tb − Tin) and side area 2HL per channel, an enthalpy balance gives the warmed limit Nu_sat = Re* Pr/2.

EQUATION Nu_dev = 0.664 √Re* Pr^(1/3) √(1 + 3.65/√Re*)
EQUATION Nu_in = (Nu_sat^(−3) + Nu_dev^(−3))^(−1/3), h_in = ka Nu_in/b

Balancing axial conduction and distributed heat loss gives the straight-fin equation k Af θ″ − h P θ = 0. A prescribed base and adiabatic tip give θ(z)/θ(0) = cosh[m(H−z)]/cosh(mH). Integration yields η = tanh(mH)/(mH), with m² = hP/(kf Af) ≈ 2h/(kf tfin). Multiply h_in by side area and η to get Gcore. Fin efficiency compares a fin with an isothermal fin of the same area. Fin effectiveness would compare with the area it replaces at the base. The reference gives η = {{eta}} and Gcore/(ρ V̇core cp) = {{capacity}}. The inlet-referenced coefficient already includes air warming, so an added NTU correction would double count it.

--- PAGE ---

# Spreading, materials and physical limits

## Centered source on a finite base

A centered isoflux rectangle supplies a plate with adiabatic sides and a uniform Robin cooling condition at its top. Use hR = Gcore/(LW) to represent the individual fin roots and air temperatures by a spatially uniform top boundary. The solution gives the footprint-averaged bottom temperature. The case offset represents the additional difference to the probe datum. Culham et al. [5] support resolving spreading and contact separately, particularly as the footprint shrinks.

Separate Laplace's equation into lateral cosine modes with wavenumbers λij = 2π √[(i/L)² + (j/W)²] for a centered patch. Each mode solves θ″ − λ²θ = 0. Impose flux below and the Robin boundary above to obtain the ratio of bottom temperature amplitude to imposed flux amplitude.

EQUATION Zλ = [1 + (hR/kλ) tanh(λ tb)] / [kλ tanh(λ tb) + hR]
EQUATION Rspread = Σ′ wi wj Zλ/(LW), wi = 2 sinc²(i Lsource/L) for i > 0

Here sinc(x) = sin(πx)/(πx). The zero-index weight is one, and the width weights follow the same pattern. The weights are squared because each mode is excited and sampled over the same patch. The primed sum omits the uniform mode. Its impedance divided by plate area is tb/(k LW) + 1/Gcore, which is already represented in the network. A full-base patch makes the nonuniform weights vanish. The reference gives {{mode80}} and {{mode160}} K/W at 80 and 160 indices per axis and uses 80 for screening.

## Assumed materials and boundaries

- Kaiser 6061-T6 plate data give 167 W/(m K) and 2700 kg/m³ near room temperature [8]. Hydro reports 201 W/(m K) for 6063-T6 [9]. A suitable cut extrusion could save machining. Bonded or inserted fins add a further joint.
- Near-room dry air uses 1.85 × 10⁻⁵ Pa s, 0.0263 W/(m K) and 1006 J/(kg K), with ideal-gas density at the inlet. The rounded engineering inputs are consistent with NIST transport and state data [6, 7]. The reference uses ρ = {{rho}} kg/m³ and Pr = {{pr}}. The model fixes transport properties. High rise or strong recirculation warrants a property and boundary-condition check.
- Two long fin faces exchange heat. Core floor, tips, ends and bypass heating are omitted. The air-side perturbation probes how the result changes when effective conductance shifts. Use 0.1 ≤ Re* ≤ 100, b/H ≤ 0.15, and Re_Dh ≤ 2000 for screening. The aspect ratio and hydraulic Reynolds ceilings are project choices. Within these limits the model still assumes uniform channel entry and small interaction between the core and bypass.
- Film properties, preload, flatness and coverage remain unconfirmed. The removable mount should reproduce contact conditions. Validation needs an independently justified case probe location and airflow range to distinguish joint and convection effects.

--- PAGE ---

# Pressure losses and the installed blower

For no-slip laminar flow, use the Darcy definition fD = Po/Re_Dh with Dh = 2bH/(b+H) and Re_Dh = ρuDh/μ. The rectangular Poiseuille polynomial [2] is checked against the exact series. As sidewalls move far apart, the pressure gradient approaches 12 μu/b². The reference has Re_Dh = {{reh}}, Re* = {{res}} and an estimated hydrodynamic entrance length of {{entr}} mm versus 55 mm of passage.

For an initially uniform inlet, Muzychka and Yovanovich [3] combine short-entry and fully developed limits. Let ℓ = √(bH), Reℓ = ρuℓ/μ, and L⁺ = L/(ℓ Reℓ). Both the Fanning friction-factor definition and Reynolds number change with the characteristic length.

EQUATION Fapp = √[(3.44/√L⁺)² + (Po/4 · (ℓ/Dh)²)²]
EQUATION Δpbranch = 4 Fapp/Reℓ · L/ℓ · ρu²/2 + Klocal ρu²/2

Core, tip and side paths share the fin-section pressure drop. Their flows sum to duct flow. The entry term includes velocity profile growth. Separate K terms represent distinct geometric and mixing losses. M1 uses the developing static drop as a lumped pressure cost with bulk-velocity losses. Kinetic flux and mixing require separate treatment if the model is refined.

FIGURE fan_operating_point.png
CAPTION Figure 1. Static-basis intersection at the reference geometry. Operation near the free-air endpoint makes the estimate sensitive to recovery and installation.

Delta reports typical curves for the two 12 V candidates [10, 11]. The model interprets the ordinate as fan static pressure, uses 215 mm² nominal outlet area from the drawings and assumes 1.2 kg/m³ catalog reference density. Under this convention the total rise is static plus outlet velocity head [4]. In the nominal case, the jet loss coefficient of one offsets the outlet velocity-head credit. The separate duct-face coefficient includes guards, plenum and final exhaust. The estimate gives {{ptotal}} Pa total and {{pstatic}} Pa static, with {{pair}} W fluid power. Actual electrical draw is unmeasured. Catalog test planes and installed losses are unresolved. The favorable recovery scenario requires head beyond the digitized range and is retained unresolved.

--- PAGE ---

# Verification and published comparisons

The director approved revision 0.2. M1 criteria were frozen before design evaluation. The verifier independently derived reference values and later reproduced the nominal network with a separate pressure-space solver and modal base implementation.

| Closed-form case | Reference | Model | Relative error |
| --- | --- | --- | --- |
| Uniform slab heat rate | 512.500 W | {{slab}} W | {{slaberr}}% |
| Developed parallel plates | 4.625000 Pa | {{plate}} Pa | {{plateerr}}% |
| Developed rectangular channel | 5.107886 Pa | {{rect}} Pa | {{recterr}}% |

The run checks pressure, continuity and heat residual limits of 10⁻⁶ Pa, 10⁻⁹ m³/s and 10⁻⁶ W. It checks branch balance and the air capacity ceiling. Tests exercise analytical limits, the dimensionless entry equation, spreading convergence, no-leakage and no-parasitic behavior, fan curve termination, invalid inputs and replay of a geometry variant. The verifier's exact rectangular series and 160-mode calculation reproduced nominal through-fin flow and source rise to within 0.00055%, under the independent 0.1% M1 tolerance [13].

An independent review found that the initial export overwrote exchanger dimensions with package dimensions and used the overwritten width to evaluate adverse cases. The original grid is preserved with its reason for supersession. Geometry and envelope fields now have separate keys, and the matching grid row reproduces the direct adverse calculation. The reviewer also checked the conditional static/total pressure interpretation and the uncertainty needed for V-14. [13]

FIGURE published_heat_transfer_check.png
CAPTION Figure 2. Eight experimental points digitized from Teertstra et al. Fig. 7. The comparison recomputes their fin correction and yields {{papererr}}% RMS difference.

The authors reported 2.1% RMS and 6% maximum difference for their own prototype. They give ±2.5% uncertainty for derived modified Re and ±2% for derived Nu. Manual reading adds roughly ±1.5%. Their taller shroud, higher loading and measured approach flow differ from this design. The comparison checks use of the correlation against published data. Muzychka and Yovanovich's rectangular cases [3] are numerical references for developing pressure drop. Hossain et al.'s varied-clearance comparisons [12] offer an external target for bypass. The project hardware has yet to be tested.

--- PAGE ---

# Geometry, fabrication and fan tradeoffs

The grid varies width (55, 65, 75 mm), height (20, 27, 34 mm), and fin count (13, 16, 18, 21), keeping 55 mm flow length and 1.6 mm thickness. Of {{grid_all}} evaluations, {{grid_pass}} pass the nominal screen and the separate stress check. The other four breach the project thermal aspect-ratio limit. None pass the combined adverse screen. The nominally passing rows are nondominated on the five chosen objectives of thermal margin, mass, branch pressure loss, slot ratio and cost allowance. The broad Pareto set calls for comparing concrete fabrication options.

| Candidate | W × H (mm), fins | 20 W rise (K) | Drop (Pa) | Mass (g) | H/b |
| --- | --- | --- | --- | --- | --- |
{{grid_table}}

FIGURE design_trade_space.png
CAPTION Figure 3. Nominal guarded margin versus exchanger mass. The strongest nominal margin corresponds to a particularly deep and narrow slot.

M1-grid-01 is the lightest nominally passing case and has the smallest depth/gap ratio. Carry M1-grid-27 as a lower-slot-ratio comparison to the reference with useful nominal headroom. M1-grid-12 has the best nominal margin but asks for 34 mm depth at 1.07 mm gap. M1-grid-36 has the smallest adverse rise of the grid and still fails. Slot count, blank volume and H/b estimate fabrication difficulty. Cutter reach, stiffness, corner radii, extruded profile availability and tooling charges need shop review. A monolithic extrusion cut to length can reduce chip removal and avoid milling the integral fins.

The reference fit budget reserves 64 mm for blower, transition and guard. A 51.3 mm inline blower body leaves about 12.7 mm in that allowance for transition and guarding. A folded or angled plenum merits investigation if fit and flow uniformity conflict. The estimate leaves actual service access and blower inlet obstruction for later checks.

The lower-power Delta M-F00 gives {{m_flow}} L/s through the fins and {{m_rise}} K rise at 20 W, versus {{qcore}} L/s and {{rise20}} K for the HH-F00. Its typical/catalog maximum power is 1.20/1.80 W versus 2.52/3.84 W. Both pass the nominal reference screen. The smaller blower gives {{m_adverse}} K rise under the combined adverse assumptions. Catalog power describes rated data, and no installed electrical draw has been measured.

--- PAGE ---

# Sensitivity, metrology and decision margin

The estimate moves more with interface and air-side conductance than with nominal aluminum conductivity. The high dry contact resistance adds {{contact_delta}} K to the 20 W rise. Raising case-to-footprint resistance adds {{case_delta}} K, and the low air-side factor adds {{air_delta}} K. These scenario values have no assigned probabilities.

FIGURE reference_sensitivity.png
CAPTION Figure 4. Largest resolved one-at-a-time changes about the nominal 20 W case. Bars measure changes relative to nominal.

| Combined scenario | Core flow (L/s) | 20 W rise (K) | Guarded margin (K) |
| --- | --- | --- | --- |
{{scenario_table}}

With nominal solid inputs, two resolved flow examples from {{vind_lo}} to {{vind_hi}} L/s give prediction spans of {{span10}} K at 10 W and {{span20}} K at 20 W. Illustratively adding 2 K of remaining expanded error half-width leaves best-centered half-widths of {{half10}} and {{half20}} K. The 20 W value exceeds the {{tol20}} K tolerance using the nominal prediction as a proxy for the future observed rise. The actual V-14 tolerance depends on that observation. The smaller 10 W span can still miss if off-center. Both endpoints are scenarios, and recovery beyond the curve endpoint is unresolved.

Use paired case and inlet probes with a documented reference and attachment method. Measure electrical input at the heater terminals. Tachometer speed can help control repeatability. A calibrated flow fixture or pressure/flow map can constrain installed flow independently. Fixture backpressure, face-flow nonuniformity and tap location matter at the small fin-channel pressure drops. A pressure-only estimate needs a calibrated relation and uncertainty assessment. Independent hardware cutoff and heater power interruption are separate from steady data acquisition. Commissioning should cover the hottest protected location, probe lag and possible temperature rise after interruption.

--- PAGE ---

# M2 handoff and source record

Keep revision 0.2. Nominal margins justify retaining the 20 W target. The adverse cases identify assumptions to improve before revising dimensions or requirements. The reference planning allowance is USD {{cost}}, including USD 40 for shipping, tax and contingency. A USD 25 shop charge brings it to USD {{paid}}, above the cap. Current stock, required instruments, tooling and shop charges remain open. The estimate assumes bench and shop access and supports conditional feasibility.

M2 should qualify generic CAD, drawing and mesh transfer and CFD benchmarks before using project geometry. Recheck disk and obtain director authorization for provisioning. Use the slab and developed channel as independent benchmark cases, and use published developing duct and bypass comparisons to challenge assumptions. In M3 prioritize inlet maldistribution, plenum and shroud losses, and source-to-fin spreading. Compare the reference with a manufacturable alternative using verified CHT. Bound contact behavior and installed flow independently before freezing bench comparison inputs. Procurement, manufacture and physical testing each require director authorization.

The pipeline ingests named design, fan and correlation data, validates inputs and captures a manifest with hashes, dependency versions and output files. Its locked local analysis supports M2 adapters without requiring CAD or CFD dependencies in M1. See [analysis/README.md](../../analysis/README.md) for commands, exact PDF generation and output locations.

## References and access

[1] Teertstra, Yovanovich & Culham, “Analytical Forced Convection Modeling of Plate Fin Heat Sinks,” J. Electronics Manufacturing 10, 253–261. [Author-hosted full text](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl02-1.pdf).

[2] Shah & London (1978) rectangular polynomial, reproduced by [Sandia/DOE, Eq. 5-7](https://curie.pnnl.gov/sites/default/files/sandiadocs/M4SF-20PN010207-Summary-of-Progress-Modeling-Compressible-Flow-in-Microchannels.pdf). Exact series in [Miyoshi et al. (2024), Eq. 7.1](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/80BCA5C69D1A6F51FFF30173615C9BF8/S0022112024005056a.pdf/fully_developed_flow_through_shroudedfin_arrays_exact_and_asymptotic_solutions.pdf).

[3] Muzychka & Yovanovich (2009), “Pressure Drop in Laminar Developing Flow in Noncircular Ducts.” [Full text, Eqs. 65–71](https://fluidi.mas.bg.ac.rs/mfPhD/jupyter/lesson-1/links/JFG111105.pdf).

[4] AMCA 201-23, [fan pressure and system effects](https://www.amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-201-23.pdf).

[5] Culham, Khan, Yovanovich & Muzychka (2007), [plate-fin material and spreading study](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl07-9.pdf).

[6] Lemmon & Jacobsen (2004), [NIST air transport properties](https://www.nist.gov/publications/viscosity-and-thermal-conductivity-equations-nitrogen-oxygen-argon-and-air). [7] Lemmon et al. (2000), [dry-air equation of state](https://srd.nist.gov/jpcrdreprint/1.1285884).

[8] Kaiser, [6061 plate](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1015/Kaiser_Aluminum_6061_Sheet_Coil_and_Plate.pdf). [9] Hydro, [6063 extrusion](https://www.hydro.com/globalassets/08-about-hydro/hydro-worldwide/germany/extrusion-germany/alloy-data-sheets/hydro-en-aw-6063.pdf).

[10–11] Delta Electronics, [BFB0512HH-F00](https://www.delta-fan.com/Download/Spec/BFB0512HH-F00.pdf) and [BFB0512M-F00](https://www.delta-fan.com/Download/Spec/BFB0512M-F00.pdf) rated data, curves and drawings.

[12] Hossain, Culham & Yovanovich (2007), [plate-fin bypass comparison](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl07-8.pdf). [13] [Independent verification](../../reviews/m1_verification.md). [14] [Literature and feasibility record](../../reviews/m1_research.md).
