# Project status

**2026-11-26 · Revision 0.2 approved · M1 and native M2 complete.**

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
- The qualified CFD scope is fully developed planar momentum plus steady solid/fluid heat transfer with ideal contact. The original cold-inlet corner pilot and revised condition are retained in [D-019](DECISIONS.md#m2-execution). General three-dimensional CFD and Fusion runtime handoff are pending.

## Risks and next action

| Item | Resolution point |
| --- | --- |
| Installed flow and local maldistribution | M3 general CFD qualification, then guard, plenum and fin bank studies. One recovery scenario reaches the end of the catalog curve. Establish credible independent installed-flow bounds before V-14. |
| Interface and heater datum | M3/M4 identify the heater and mount, establish usable bounds on contact and case-to-footprint resistance, and map the future case probe into the analysis and CFD. |
| Shop and meter inventory | M4 confirm tools, available extrusion or machining, meter/probe calibration capability, facility charges and costed BOM below the cap. Resolve the 1 mm nominal length margin using actual guarding and service access. |
| Cutoff and guard | M4/M5 define hottest protected point, probe lag, peak and reset evidence under the approved hazard procedure. |
| Tooling and storage | The native CAD/drawing/mesh path is qualified. General CFD requires director approval for the pinned headless guest proposal and fresh disk checks. |

The next technical task is the M3 general-solver qualification and matched developing-flow and bypass comparisons, before module geometry selection. Director approval is required for the [Multipass and OpenFOAM proposal](reviews/m2_research.md#candidate-approval-scope-and-commands). The [M3 risk plan](reviews/m2_research.md#m3-decision-plan) records airflow, pressure, interface, robustness, fabrication and metrology actions. Procurement, manufacture and physical testing each require separate director approval.
