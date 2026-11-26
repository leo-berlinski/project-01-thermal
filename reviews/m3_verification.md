# M3 independent specialist verification

2026-11-26 · Revision 0.3 · Independent verifier review against [frozen M3 criteria](../simulation/m3/M3_CRITERIA.md), [requirements](../REQUIREMENTS.md), and [verification plan](../VERIFICATION.md).

I reviewed the director brief, baselines, candidate inputs, and working model source. I reproduced the early duct-pressure solution with the exact rectangular series, independently inverted pressure against the digitized fan curve, recomputed the thermal network with its independent modal spreading series, and evaluated the broad extrusion with a finite rectangular combined-entry coefficient. The reproduced results are analytical calculations and engineering estimates. All airflow and system performance remain pending physical validation.

## Initial independent calculations and findings

### V-12 and V-13: selected hydraulic and thermal model

For clear slot dimensions \(b \le h\), the exact laminar developed pressure gradient per bulk speed is
\[
 \frac{12\mu}{b^2\left[1-\frac{192b}{\pi^5h}\sum_{j=1,3,\ldots}\tanh(j\pi h/(2b))/j^5\right]}.
\]
I summed the first 100 odd terms, computed the apparent development term separately, and inverted each pressure branch with 61 bisections. A second pressure bisection matched the summed core, tip and side flows to the density-corrected, piecewise-linear nominal fan curve. I used a 0–110 Pa pressure bracket and checked that the solution fell inside the fan data. For the thermal reproduction I evaluated the combined entrance/saturated inlet-reference Nusselt relation, applied the capacity limit and adiabatic-tip fin efficiency, and summed the patch-to-Robin spreading resistance over the two symmetric axial indices from 0 to 80. The independent calculation imported neither design nor model code. The following values use initial CAD-independent loss assumptions.

| Initial 22 mm plenum / 0.60 mm gap | Independent | Development calculation |
| --- | ---: | ---: |
| Through-core flow, L/s | 3.782535 | 3.782273 |
| Total flow, L/s | 3.830315 | 3.83005 |
| Core bank loss, Pa | 52.61473 | 52.61980 |
| Hydraulic Reynolds number | 863.214 | 863.154 |
| Case at 20 W, 30 °C inlet | 48.68332 °C | 48.68359 °C |
| Case at 22 W, 30 °C inlet | 50.55166 °C | 50.55195 °C |
| Simultaneous adverse 22 W case | 68.15875 °C | 68.15932 °C |

The different developed friction evaluation explains the small pressure and flow differences. This demonstrates arithmetic verification under matched assumptions only. Independent consistency for the actual system depends on the guard, leakage, fan installation and heater contact bounds.

### V-11, V-13: restriction mismatch in first guard geometry

The initial exhaust profile generated one row of eight 4 × 7 mm slots, with 224 mm² gross area before fin masking. At the initial total-flow estimate of 3.83 L/s this requires about 17.1 m/s through the slots and 170 Pa jet dynamic pressure. The entire fan's catalog shutoff is about 105 Pa at its reference air density. The engineering model at that time used a common loss factor of 2.5 on the approximately 1,070 mm² gross face area basis, representing about 19 Pa. This materially understated exhaust restriction. With an additional full slot jet dissipation term referenced to 224 mm², my independent calculation gives 2.143 L/s core and 53.80 °C at 22 W before adding simultaneous adverse conditions or intake effects. This is an engineering scenario rather than a measured loss value. A low-blockage guard and an explicit CAD-linked loss estimate are needed to resolve the geometry and model discrepancy. Retain the low-area initial plate as a rejected pilot.

### V-12, V-13: broad extruded alternative and closure applicability

The broad extrusion has gap/height about 0.466 and modified Reynolds number above 100, outside the adopted plate-fin domain (gap/height ≤0.15, modified Reynolds number ≤100). A converged calculation with the same extrapolated film closure cannot establish reference thermal feasibility. I separately evaluated the mean uniform-wall-temperature finite rectangular combined-entry correlation with \(s=\sqrt{bh}\), Fanning \(fRe_s=(f_DRe_{Dh}/4)s/D_h\), and \(z^*=L/(s Re_s Pr)\). For 2.104 L/s through the initial baseline's core I obtained 26.87–26.89 W/(m² K), spanning the two shape-parameter endpoints. With 30% additional film coefficient, 0.01579 m² including both fins and the floor, perfect fin conduction, zero base/spreading resistance, and nominal 0.4325 K/W contact and case resistance, the estimate was still 79.1 °C at 20 W. This optimistic engineering scenario supports deprioritizing the alternative, even though the mixed heated-wall geometry is outside the exact correlation boundary condition. [Muzychka and Yovanovich, 2004, Eqs. 45–46 and Table 5](https://www.mhtlab.uwaterloo.ca/pdf_papers/mhtl04-22.pdf).

### V-12, V-13: center-channel starvation

A linear channel flow skew preserves the approximate mean flow beneath the centered heater. A hub and pressurized plenum can produce a symmetric center deficit which the linear scenario cannot probe. Evaluate a conservative center-depletion envelope independently of the linear edge skew, then cold-test approximate distribution and installed flow with the actual guards as M4/M5 plans. A numerical heat transfer result with prescribed channel flows cannot establish actual plenum distribution. Higher-fidelity flow simulation is optional only if a consequential fixture choice cannot be resolved with guarded cold measurements.

### V-11, V-05, V-08: mechanical and test interfaces

The initial nominal fan shanks stopped at the transition mating plane. The clamp straps meet the side wall geometrically, and the case datum and sensor routes need positive attachment, preload and service access definition. Require actual fastener engagement, guarded terminal penetrations, closed and positively retained seams, and demonstrated sensor contact and in-plane heater position before release. Fan lower frame clearance is approximately 1 mm above the module underside, so a representative mount and independent intake boundary must be defined for validation. Keep intake and outlet far enough from walls and the support surface using a removable bench fixture if necessary. Confirm exact stock fin profile, bore/end corner features and mount tolerances by supplier STEP or receipt measurement before freezing manufacturing dimensions.

## Independent conjugate calculation and distribution challenge

I wrote a separate Cartesian finite-volume calculation using per-channel analytical segment integration in place of forward advection with one outlet state. Within each streamwise interval, let `C = ṁ cₚ` be the stream heat-capacity rate, `Gⱼ` the wall-to-fluid conductance for wall cell j, `T* = Σ(Gⱼ Tⱼ)/ΣGⱼ`, `N = ΣGⱼ/C`, and `a = (1 − exp(−N))/N`. The fluid mean used in each wall link is `a T_in + (1 − a) T*`, and its outlet is `exp(−N) T_in + (1 − exp(−N)) T*`. These relations conserve wall heat and stream enthalpy and evaluate the exponential exactly for a piecewise constant wall state. I coupled the wall and fluid using a separate sparse linear assembly. The solid mesh aligns lateral faces with both sides of every fin, includes two base depth cells, and compares 12 × 5 and 18 × 8 streamwise and exposed fin-height subdivisions with fixed feature-aligned lateral cuts. The finer independent solve uses 7,308 unknowns and the maximum temperature change across the cases is below 0.050 K. Net energy discrepancies are below 2 × 10⁻¹² W. Geometry is 60 × 60 mm, 2.8 mm base, 29 nominal 0.5 × 18.2 mm fins, and centered 40 × 20 mm patch. Manufactured features and actual measured inlet flow are pending.

| Conditional input and profile | Case estimate at 30 °C inlet | Interpretation |
| --- | ---: | --- |
| Early 3.7825 L/s core with uniform channels, 20 W | 48.487 °C | Independent finite-volume estimate |
| Early 2.0424 L/s adverse core with uniform channels, 22 W | 67.824 °C | Adverse material, contact, case path and film also applied |
| Same adverse case with linear edge skew from 0.35 to 1.65 | 68.684 °C | Near-center channels retain approximately mean flow |
| Same adverse case with middle third at 0.25 pre-normalization weight | 69.951 °C | Partial hub/center deficit scenario |
| Same adverse case with middle 45% at 0.10 pre-normalization weight | 73.233 °C | Severe center-deficit scenario crosses 70 °C |

I normalized every profile to the same total core flow in a given scenario. The shared plate-fin empirical film closure and fixed geometry remain common assumptions of the independent and production simulations. The independent method evaluated numerical implementation error and sensitivity to a profile not represented by the first model. It did not measure the actual fan, grille or plenum performance.

## Revised design check

I repeated the hydraulic calculation for the revised grille and the corrected characteristic length. Conversion of the entrance Fanning relationship to pressure gives `Δp_entry = 6.88 √(μρLu³)/Dh`. This follows by inserting the square-root-area Reynolds and streamwise development definitions into the Fanning pressure equation, whose hydraulic-diameter conversion is distinct from the Reynolds characteristic dimension. I preserved the M1 comparison above under its earlier convention.

The selected CAD grille pattern has 12 columns and four rows of 4 mm clear squares, or 768 mm² before the capture frame. The modeled open fraction is 72.30% of the 56.5 × 18.8 mm fin-bank outlet. Nominal outlet loss addition is 0.79473 on the face dynamic head. The model's generic allowance for other face losses and the more severe adverse coefficients remain engineering estimates. The 2.5 mm gap between the fin end and rear grid allows flow around grid struts. Nominal open fraction does not establish installed losses. A guard cutoff study should compare the same fixture with two known screened-guard specifications using a protected cold method.

| Revised independent check | Calculated |
| --- | ---: |
| Nominal core / total flow | 3.574949 / 3.625216 L/s |
| Nominal divided leak flow, tip / sides | 0.049041 / 0.001227 L/s |
| Bank pressure loss / fan static pressure | 56.55335 / 73.35927 Pa |
| Nominal hydraulic Re / thermal modified Re | 815.841 / 11.039 |
| Analytical case at 20 W / 22 W | 48.90805 / 50.79885 °C |
| Independent conjugate at 20 W | 48.70035 °C |
| Adverse core / total flow | 2.024196 / 3.017947 L/s |
| Same adverse flow with production combined bank bias | 70.97446 °C at 22 W |

The updated stress profile multiplies the edge factor `1 + 0.65 y` by the center factor `0.25 + 0.75 y²` for normalized channel index `-1 ≤ y ≤ 1` before normalizing total core flow. It reproduces a temperature excursion even with algebraic pressure closure and numerical conservation. Over a small independent planning sensitivity, 2.25 L/s core and aggregate case-plus-contact resistance 0.65 K/W yield 64.72 °C at 22 W with adverse material, film coefficient and distribution. With 0.88125 K/W, the same flow yields 69.80 °C. These values can guide instrument selection and commissioning bounds, contingent on the stated model assumptions. They are separate from the frozen M6 pass/fail criteria.

An inexpensive design-information sequence at M4/M5 is a guarded cold core pressure differential and an outlet traverse with the chosen intake and rear guards, then a controlled low-power source versus adjacent base temperature measurement on the real assembly. An inclined manometer with independently verified zero and repeatability is feasible for pressure differences of tens of pascals. An adapted, independently checked capture hood or area traverse can anchor the pressure/flow estimate. Quantify hood backpressure and retain position-specific readings to detect center depletion. Freeze any resulting admissible airflow and contact interval before the held-out V-14 runs. Distinguish model estimates and measured readings in the released experiment record.

## Production comparison, artifacts and disposition

The selected production hydraulic estimate is 3.574763 L/s core and 56.55688 Pa bank pressure. The independent exact-series difference is +0.0052% in flow and −0.0063% in bank pressure. The production analytical estimates are 48.90826 °C at 20 W and 50.79908 °C at 22 W. The independent conjugate prediction differs from production by +0.03282 K at 20 W and +0.01379 K for the combined 22 W case. These are solver and formula agreement figures under shared assumed physics.

| Verified numerical item | Reference extrusion | Selected skived axial |
| --- | ---: | ---: |
| Total cells from coarsest to finest | 584, 4,336, 34,016 | 2,096, 15,424, 120,704 |
| Nominal 20 W case temperature, fine | 103.228 °C | 48.668 °C |
| Nominal 22 W case temperature, fine | 110.551 °C | 50.534 °C |
| 22 W combined adverse case temperature, fine | 165.044 °C | 70.961 °C |
| Fine-pair case-rise difference, relative | 0.24082% | 0.49853% |
| Fine-pair substrate-footprint rise difference, relative | 0.2731% | 0.9290% |
| Apparent case resistance at 20 W | 3.6614 K/W | 0.9334 K/W |

Recomputed outlet enthalpy independently from saved channel exit fields and flow using `ρ cₚ Σ(Qᵢ ΔTᵢ)`. For both configurations, I matched the 20 W heat input to within 2 × 10⁻¹⁰ W on all three grids. I reconciled the finite cells and geometry masks in each exported mesh and found positive flow in every channel. The analytical slab, plug-flow outlet and rectangular friction discrepancies are below 2%, with the largest 0.12234% for plug transport. Mass balance is structural in this prescribed-flow model. The development and installation components of the pressure model retain separate physical uncertainty.

The production comparison resolves the numerical discrepancy for the rejection of the stock 3.5-inch extrusion. Its 103.23 °C nominal conjugate case and 79.12 °C optimistic floor-heating screen are far from the design objective. The selected module passes the nominal modeled temperature and resistance criteria with more than 20 K thermal margin at 20 W, which supports proceeding to M4 detailing. Its combined scenario fails the 70 °C stress screen. An installed-flow and case/contact bound is the next decisive evidence. The permanent M6 criteria still apply.

I independently opened both assembly STEP files with OpenCascade and verified millimeter metadata, positive enclosed solid volumes, assembly sizes and closure. Envelopes measured 118.40 × 63.00 × 61.00 mm for the selected design and 116.00 × 91.90 × 50.47 mm for the extrusion. Selected enclosure length has 1.60 mm total room to the limit and 0.10 mm remaining after the declared 1.50 mm margin. Low-profile, captured fastening and measured supplier tolerances are consequential. The production rear grille measured 768.0 mm² of open squares by subtracting its independent STEP volume divided by the plate thickness from the plate outline area. I extracted the report from both drawing sheets and visually checked the selected views. The 2:1 section label was corrected to physical 60.00 × 21.00 mm after the review found the earlier 120.00 × 42.00 callouts. First-draft drawings and guard geometry were retained or described as pilots.

### Cost, test and release conditions

The selected budget is conditional on existing or borrowed supplies, calibrated meters, reference tools, low-cost fabrication and the quoted shipping allowance. Double-counting contingencies and hidden tooling costs would distort the assessment. The two sampled catalog unit prices for the selected fan and sink are about $18.51 and $11.35, before freight or taxes. With the snapshot common allowances the $138.72 total includes $18 contingency and $22 freight/tax, leaving $11.28 to the $150 threshold. Confirm quoted carts, stock and instrument access at M4. A material shop charge or required equipment purchase needs its own budget reconciliation before release.

The HS50 6R8 J nominal heater requires about 11.66 V at 20 W and 8.25 V at 10 W. Keep 12 V fan command unchanged using a second independently current-limited supply channel or a separate suitable heater regulator. Two existing supply channels support the forecast. At the high resistance tolerance and 12.0 V directly at the terminals, nominal cold power is only about 20.17 W before actual lead and supply limits. A 22 W stress simulation covers performance at a power above nominal. Actual acceptance uses measured power and frozen intervals. Verify protection without heater control software. The thermostatic cutoff, manual disconnect, fusing, and a deliberate-reset latch must remove actual heater power through a suitable DC-rated path. Check stuck reset behavior and the relative location and lag of the temperature sensor. A 70 ± 5 °C thermostat leaves at most 5 K for hotspot offset and overshoot against an 80 °C peak limit in the worst tolerance case. Confirm exact catalog selection, mounting interface, guarded terminals and bore/guard accessibility in M4. [Cantherm CS-7 manufacturer ratings](https://www.cantherm.com/product_post_type/r53/).

| Consequential decision | Fidelity disposition |
| --- | --- |
| Broad extrusion versus dense skived bank | Sufficient. Large thermal separation survives the optimistic wide-channel alternative model. Preserve rejected geometry and its results. |
| Selected nominal conduction and heat transport | Sufficient for M3. Two separate numerical methods support the estimated case temperature under shared film, airflow and interface assumptions. |
| Clearance choice, installed flow and distribution | Sufficient to select and design shrouding provisionally. Insufficient to guarantee the 22 W combined stress state. Use cold pressure and airflow characterization and retain failed stress evidence. |
| Heater, interface and mounting choice | Sufficient for preliminary concept release. Case-to-footprint resistance, bond line, preload and probe relationship require a measured commissioning bound. |
| Guarding, independent protection, budget and safe physical operation | Pending. CAD clearance and preliminary forecast support detailing. Final guard access analysis, hardware rating, trip/reset evidence, stock, budget and director authorization are separate release gates. |

### Disposition of initial findings

- The revised low-blockage outlet addresses the initial gross-flow inconsistency. Installed guard pressure remains an estimated fixture effect. Retain measured pressure and a guarded-cold flow check as M4/M5 work.
- The extrusion now uses the finite rectangular film closure and retains a deliberately optimistic comparison. The heat exchanger option remains rejected on modeled performance.
- The production scenario now includes center-depletion and edge-bias factors together, and reports the predicted stress excursion. The independent reimplementation confirmed that result.
- The revised CAD includes terminal boots in the cover relief and extends the fan shanks into the transition region. The drawing reports physical widths at enlarged scale. Final fastening engagement, terminals, probe protection and closure require actual hardware and M4 inspections.
- The recorded 18 mm axial transition pilot interfered with the terminal boot by approximately 3.09 mm³. The nominal 22 mm transition keeps the inlet architecture, and the same-span higher-clearance case provides a changed-parameter verification alternative.

### Changed-input and final bundle audit

The 22 mm transition / 0.90 mm tip-clearance variant reimported as 29 closed valid solids with the same 118.40 × 63.00 × 61.00 mm envelope. The operating height remained fan-limited. The variant predicts 48.710 °C at 20 W and 50.581 °C at 22 W with a 0.50101% fine-pair case-rise change. For all nine retained mesh levels across selected, reference and changed-input trials, independently recomputed air exit enthalpy was within 2.2 × 10⁻¹⁰ W of 20 W. The largest sampled production stage RSS in this audit was 2.86 GiB, within the 4 GiB constraint. I matched all current source, saved-input, logged-attempt and product hashes across all three case manifests. I inspected the retained failed shorter-transition record against the corrected 22 mm configuration. The safety and physical affordability holds above remain unconditional M4 release dependencies.
