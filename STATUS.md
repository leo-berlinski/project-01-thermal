# Project status

**2026-11-26 · Revision 0.2 approved · M1 complete.**

The director activated the M0 baseline in the M1 execution brief. The planning package originated in commit 656bd59. Earlier criteria remain in the [0.1 archive](history/M0-0.1.md). M1 retained all 0.2 hard constraints, numerical criteria and physical acceptance rules. See the [decision log](DECISIONS.md#m1-execution).

## Completed and verified

- The [M1 package](results/README.md) provides a versioned thermal and pressure-loss model, literature comparison, automated analysis, 36 geometry cases, blower and sensitivity comparisons, and an eight-page reproducible report.
- All three closed-form benchmarks passed with relative errors at or below 0.01655%. The [independent exact-series replay](reviews/m1_verification.md) reproduced nominal flow and source rise within 0.00055%. The [M1 CLI follow-up](results/m1/verification_run.txt) addressed the director's cold-cache failure and passed all 21 tests, including cold-cache rejection and a deterministic geometry-variant replay. The [original grid](results/m1/superseded_dimension_collision/README.md) remains available with its correction record.
- The [reference calculation](results/m1/summary.json) predicts 52.07 °C case at 20 W and 30 °C inlet, 1.104 K/W apparent resistance, and 2.092 L/s through the fins. Thirty-two grid rows pass the nominal and 22 W stress screens, and every row fails the combined adverse screen. The reference adverse case predicts 75.61 °C. The lower-power catalog comparison gives a nominal 55.10 °C case and 1.433 L/s core flow. These are analytical predictions.
- The estimated package is 119 × 74 × 53.6 mm. The assumed USD 129 total requires available shop access and confirmed stock and metrology. A USD 25 shop charge would take the reference to USD 154. The cost and dimensions are planning allowances.

## Risks and next action

| Item | Resolution point |
| --- | --- |
| Installed flow and local maldistribution | M2 numerical benchmarks, then M3 guard, plenum and fin bank studies. One recovery scenario reaches the end of the catalog curve. Establish credible independent installed-flow bounds before V-14. |
| Interface and heater datum | M3/M4 identify the heater and mount, establish usable bounds on contact and case-to-footprint resistance, and map the future case probe into the analysis and CFD. |
| Shop and meter inventory | M4 confirm tools, available extrusion or machining, meter/probe calibration capability, facility charges and costed BOM below the cap. Resolve the 1 mm nominal length margin using actual guarding and service access. |
| Cutoff and guard | M4/M5 define hottest protected point, probe lag, peak and reset evidence under the approved hazard procedure. |
| Tooling and storage | M2 recheck disk and qualify the generic CAD/drawing/mesh workflow. Obtain director approval for provisioning any new system-wide CFD or guest tools. |

The next technical task is the generic M2 handoff and benchmark qualification in [TASKS.md](TASKS.md). Procurement, manufacture and physical testing require separate director approval.
