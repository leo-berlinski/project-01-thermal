# Project status

**2026-11-26 · Requirements 0.4 · M4A digital gate passed · M4B procurement decision open.**

The director activated the M0 baseline in the M1 execution brief. The planning package originated in commit 656bd59. Earlier criteria remain in the [0.1 archive](history/M0-0.1.md). M1 retained all 0.2 hard constraints, numerical criteria and physical acceptance rules. See the [decision log](DECISIONS.md#m1-execution).

## Completed and verified

- The [M1 package](results/README.md) provides a versioned thermal and pressure-loss model, literature comparison, automated analysis, 36 geometry cases, blower and sensitivity comparisons, and an eight-page reproducible report.
- All three closed-form benchmarks passed with relative errors at or below 0.01655%. The [independent exact-series replay](reviews/m1_verification.md) reproduced nominal flow and source rise within 0.00055%. The [M1 CLI follow-up](results/m1/verification_run.txt) addressed the director's cold-cache failure and passed all 21 tests, including cold-cache rejection and a deterministic geometry-variant replay. The [original grid](results/m1/superseded_dimension_collision/README.md) remains available with its correction record.
- The [reference calculation](results/m1/summary.json) predicts 52.07 °C case at 20 W and 30 °C inlet, 1.104 K/W apparent resistance, and 2.092 L/s through the fins. Thirty-two grid rows pass the nominal and 22 W stress screens, and every row fails the combined adverse screen. The reference adverse case predicts 75.61 °C. The lower-power catalog comparison gives a nominal 55.10 °C case and 1.433 L/s core flow. These are analytical predictions.
- The estimated package is 119 × 74 × 53.6 mm. The assumed USD 129 total requires available shop access and confirmed stock and metrology. A USD 25 shop charge would take the reference to USD 154. The cost and dimensions are planning allowances.

## M2 completion and recovery

- Both parameter sets regenerated closed solids, two assemblies, dimensioned A4 PDF drawings and conformal STEP-derived meshes. The [M2 package](results/m2/README.md) contains the source, output fields, plots, logs, and reproducible report.
- The fine-grid slab rates are 641.28 and 601.20 W. The computed pressure losses are 4.436149 and 4.074952 mPa, within 0.087% of the respective exact solutions. The planar CHT heated-face means are 18.183801 and 19.550363 K, with fine-pair changes of 0.00381% and 0.00278%. The [independent review](reviews/m2_verification.md) checked the actual files and confirmed a separate-method agreement within 0.00026 K.
- Following the usage interruption, both production manifests matched the saved source. The verifier resumed from the prior review, audited both variants and replayed them. A drawing label-spacing correction was regenerated and checked. The final [recovery fixture](results/m2/automation/recovery.json) rejected invalid geometry, terminated the process group, rejected a changed checkpoint and recovered all nominal outputs byte-for-byte. The [M2 guide](simulation/m2/README.md#interfaces-checks-and-recovery) records restart procedures.
- The qualified CFD scope is fully developed planar momentum plus steady solid/fluid heat transfer with ideal contact. The original cold-inlet corner pilot and revised condition are retained in [D-019](DECISIONS.md#m2-execution). The director accepted this scope in the M3 brief. Fusion runtime handoff remains unverified.

## M3 completion

- Revision 0.3 adopted purpose-specific native numerical verification. Hard constraints, physical acceptance criteria and the 20 W objective remain unchanged. The M3 study screened 27 configurations and selected the Wakefield SKV606021-AL stock sink with Delta AFB0612SH-AF00, a 22 mm transition and 0.60 mm nominal tip gap. The rejected wide extrusion and 18 mm boot interference are retained in the [M3 package](results/m3/README.md).
- The selected, reference and changed-tip-gap assemblies pass the CAD validity, STEP round-trip and digital interference checks. The selected CAD envelope is 118.4 × 63.0 × 61.0 mm. It leaves 1.6 mm longitudinal headroom to the fixed limit and 0.10 mm after the declared X allowance.
- The nominal finite-volume 20 W and 22 W predictions at 30 °C inlet are 48.67 °C and 50.53 °C. The 20 W resistance is 0.933 K/W and estimated core flow is 3.575 L/s. The independent study reproduced 48.70 °C nominal and 70.97 °C combined adverse. The production adverse result is 70.96 °C at 22 W. The fit, pressure and convergence evidence and bounded workflow are linked from the [M3 report and archive](results/m3/README.md). The original M2 Danckwerts citation has been corrected.
- The $138.72 preliminary build forecast includes contingency and assumes suitable existing supply/metrology and free shop access. The independent [research](reviews/m3_research.md) and [verification](reviews/m3_verification.md) record which assumptions can change this decision.

## M4A completion and recovery

- The [Rev A package](results/m4/README.md) includes editable build123d, 42 mechanical part sets and two assembly STEPs, 21 mechanical fabrication sheets, three assembly and three electrical sheets, a technical report and illustrated build manual. The external bench enclosure has its own nominal CAD package. Both issued assemblies are valid closed solids with no unintended nominal interference. The fixed envelope is **127.4 × 92.8 × 63.0 mm**. The transverse heater places the modeled boots at **6.10 mm** from the tray sidewalls.
- Requirements revision 0.4 raises the longitudinal limit from 120 to 130 mm and stages M4A digital review, M4B purchasing and M4C as-received fit and fabrication release. The heater target remains 20 W. The [thermal sensitivity](results/m4/thermal_sensitivity.json) reproduces the original M3 adverse 70.96 °C at 22 W. Rev A stack estimates at the historical M3 flows are 50.20–53.51 °C nominal at 20 W and 72.04–75.67 °C adverse at 22 W. The new assembly's flow and interface cannot be characterized digitally by those cases.
- The [independent verifier](reviews/m4_verification.md) accepted the provisional digital package after changes to the relay pin pairs and hold circuit, terminal clearance, sheet layout and software stability checks. Both sensors now clear both heater latches. The independent replays and [release checks](results/m4/verification/README.md) cover 40 PDF pages, source/file hashes, the 0.80 mm variant, the rejected 0.95 mm input, synthetic bench reduction and 21 existing regression tests.
- The 16 GiB M4A reserve temporarily blocked release at 14.45 GiB. The director restored free space. Resumed generation began at about 17.41 GiB, and the authorized scope was preserved. No production or durable M3 results were discarded. The initial axial M4 package and fit/drawing failures are indexed in [the pilot record](results/m4/pilots.md). The standard host reserve applies after this milestone.
- The [costed BOM](hardware/m4/bom.csv) forecasts **$149.12** including **$7 contingency**. This depends on an available qualified covered E02 enclosure, fee-free shop and calibrated bench access, shared stock and the actual shipping and tax. A new listed E02 raises the forecast to **$156.44**. Pricing, availability and eligible existing equipment require M4B confirmation and director approval.

## Physical evidence and next actions

| Item | Required next evidence |
| --- | --- |
| Installed airflow, bypass and center starvation | Plan a calibrated or independently characterized airflow check, grouped exhaust traverse and pressure taps. Target a preliminary through-core lower bound of 2.25 L/s with uncertainty. |
| Interface and case datum | Fit the actual heater and positive clamp with documented preload, place a repeatable case/base pair and develop remount evidence. Use a preliminary joint plus case upper bound of 0.65 K/W. |
| CAD tolerance and guarding | Verify the supplier profile and device outlines. Confirm length stack, fixed fasteners, support and boot access, guard reach and positive retention. |
| Safety chain | Detail independent DC cutoff and manual disconnect, re-arm/held-reset and relay-contact fault dispositions, wiring, and probe/temperature lag plan. |
| Shop and instrument inventory | Confirm stock, landed cost, available tools and metrology, and a detailed forecast below the cap. |

**Next action at M4B.** Confirm the landed cart, equipment reservation, qualifying E02 inventory and no-fee shop access using the [director release checklist](hardware/m4/RELEASE.md). Record an approved forecast strictly below $150 before an explicit purchase authorization. M4C fabrication approval follows incoming measurements and independent recheck of any changed interface. M5 authorization governs unpowered checks, first energization and protective tests separately.
