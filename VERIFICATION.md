# Verification and validation plan

**Revision 0.4 · 2026-11-26 · Active baseline.** The [0.1 plan](history/M0-0.1.md#verification-and-validation-plan) remains available for historical comparison. Before evaluating a design or collecting acceptance data, record the active requirements revision, configuration, thresholds, methods, conditions, and validity rules.

## Evidence matrix

| ID | Requirement | Method and evidence |
| --- | --- | --- |
| V-01 | SYS-01 | Test. Record electrical power at the heater terminals and its uncertainty against the two load windows. |
| V-02 | SYS-02 | Test. Record both independent design-point runs, inlet and source conditions, temperature rise, heater power, apparent resistance, and guarded pass/fail results. |
| V-03 | SYS-03 | Inspection. Measure the installed 130 × 100 × 65 mm envelope including fixed hardware and record the as-built revision and instruments. |
| V-04 | SYS-04 | Inspection and test. Record supply settings, ratings, and current limiting. Measure fan and drive electrical power once at the reference setting. |
| V-05 | SYS-05 | Inspection and authorized commissioning. Check guards, ratings, current and overcurrent protection, the manual disconnect, independent cutoff, actual power interruption and deliberate reset. Record the observed trip/peak against the approved limits with appropriate independent instrumentation. |
| V-06 | SYS-06 | Review. Retain the costed BOM, forecast including contingency, and actual ledger or receipts. |
| V-07 | SYS-07 | Demonstration. Validate the channel definitions, measurement timing, instrument IDs, run rate, and raw readings. Record optional channels and their provenance when used. |
| V-08 | SYS-08 | Calibration and analysis. Document checks, instrument characteristics, configuration, repeatability, and uncertainty estimates. |
| V-09 | SYS-09 | Test and analysis. Preserve the two design-point runs and one lower-load run, data reduction, plots, and observed repeatability. |
| V-10 | ENG-01 | Analysis. Automated closed-form comparisons, derivations, baseline estimates and sensitivity, cited correlations, and validity limits. |
| V-11 | ENG-02 | Demonstration and inspection. Generate two configurations from source via the CLI. Check solid validity, assembly interfaces, STEP round-trip, and released PDF drawings and regenerable sources. Review any recorded GUI release step and the revision mapping. |
| V-12 | ENG-03 | Numerical verification. Preserve benchmark comparisons, model and mesh definitions, conservation, solution and grid convergence, run logs, and uncertainty. |
| V-13 | ENG-04 | Analysis and review. Reproduce candidate screening and constraint checks. Compare baseline and shortlist with verified decision-specific numerical heat transfer and record the selection rationale. |
| V-14 | ENG-05 | Experimental validation. Preserve the frozen model and comparison rules, held-out run IDs, as-tested input provenance, predictions and uncertainty, thermal observations, and discrepancies. |
| V-15 | ENG-06 | Reproduction and release review. Demonstrate the reruns and review the [complete package](DELIVERABLES.md) against the closeout criteria. |
| V-16 | ENG-07 | Pipeline demonstration. Replay a nominal design and parameter variant through the required stages from documented commands. Verify linked artifacts and explicit results. Run an invalid input and a controlled timeout/restart check. |

## Analytical and numerical verification

- Benchmark steady conduction through a uniform slab with fixed face temperatures and insulated sides against heat rate `k A ΔT / L`. Benchmark fully developed laminar parallel-plate flow against a pressure gradient of magnitude `12 μ u / h²` for full gap `h` and bulk velocity `u`. Match the case to each benchmark. Retain 1% relative error limits for M1 analytical checks and 2% for M2 numerical benchmarks.
- For the M2 coupled example and any future general CFD used for geometry selection, begin with three systematically refined meshes and compare the engineering quantities on the two finest meshes. The initial limits are ≤3% change in source temperature rise and ≤5% in exchanger pressure drop. Document representative sizes, refinement ratios, quality and interface pairing. Investigate irregular convergence before relying on the result. Estimate discretization uncertainty and use a grid convergence index when applicable.
- For steady CFD, require ≤1% mass imbalance relative to inlet mass flow, ≤2% thermal energy imbalance relative to imposed heater power, and ≤0.5% relative variation in each monitored output over the final 200 iterations for iterative cases. State the governing equations, boundary and interface conditions, properties, numerical methods, mesh quality, balances, monitored quantities, convergence, uncertainty, and limitations. Address solver warnings and retain useful failed cases. [NASA NPARC verification guidance](https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html) · [NASA NPARC spatial convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

For the actual M3 geometry use the [frozen M3 criteria](simulation/m3/M3_CRITERIA.md). The [M3 evidence](results/m3/README.md) closes ENG-04/V-13 and the preliminary M3 portions of V-11, V-12 and V-16. M4 manufacturing release and M6 quantitative validation retain their own gates.

## Minimum bench program

1. Obtain authorization for inspection or physical tests under the procedure. Confirm the as-built configuration, supply limits, protection, guards, ranges and measurement setup. Commission and demonstrate the hardware trip using a method chosen by the hazard review. Deliberate airflow interruption at full load is an optional separate test with its own authorization.
2. Verify temperature probes have plausible agreement at a shared temperature and check the relevant range where feasible. Use documented sensor and meter accuracy, placement, resolution, repeatability, and a suitable temperature reference if needed to meet the uncertainty targets. A paired-probe comparison can reveal relative offset. It does not establish absolute temperature accuracy by itself. Document the reference source and uncertainty. Capture electrical power at the heater terminals, using a method valid for its supply and waveform.
3. Use one reference fan setting and two loaded conditions. Collect two high-load runs from independent cold starts within 2 K of inlet temperature and one lower-load run. Use at least six paired temperature records across a steady interval of at least five minutes, with gaps of at most 60 s and absolute source and inlet slopes ≤0.2 K/min. Align readings closely enough for the uncertainty budget. For stable DC read heater voltage/current or power at the start and end of the interval and require variation ≤5% of their mean. Use time-averaged measurements appropriate to varying or switched power. Record observations and whether the steady interval satisfies the load conditions. Compare the design-point repeats and investigate differences in resistance above the greater of 0.20 K/W and the uncertainty of their difference.
4. Record probe checks, cold starts, fan settings, actual power, inlet temperatures, steady windows, trips, and missing or excluded readings by run ID. For additional measurements report instrument range, reference and fixture effects. Where a flow range is derived from fan and system curves, retain the source data, assumptions and sensitivity bounds and label the quantity as an estimate. An indirect estimate remains distinct from a direct measurement.

## Thermal comparison with models

- Freeze model inputs, calibration, admissible as-tested boundary substitutions, metrics, and held-out setpoints before acceptance data. Use the first valid design-point run and the first valid lower-load run at the reference fan setting for out-of-sample comparison. Retain the second design-point run for repeatability and system acceptance. Use actual measured heater power and inlet temperature. For airflow, use a credible independent measurement or a bound defined from evidence independent of the held-out temperatures. Propagate its uncertainty and report the thermal comparison as conditional when using the estimate. Avoid tuning flow, contact resistance, or heat loss to the held-out temperatures.
- Compare the analytical and numerical predictions for temperature rise and apparent thermal resistance at the same source datum and power definition. The initial quantitative validation criterion for each model and each point uses temperature-rise error `|e| + U(e) ≤ max(4 K, 20% of the measured rise magnitude)`. If only a credible airflow interval is known, evaluate the prediction across it, include remaining uncertainty, and require the entire resulting error interval to fit within the tolerance for a pass. Record thermal resistance as a secondary comparison derived from the same measurements. Unsupported airflow bounds or an uncertainty that prevents a quantitative decision yield an inconclusive result. Report any measured pressure loss or airflow separately, with its own uncertainty. A thermal-only comparison supports no independent pressure-drop or airflow validation claim.
- Report results before adjusting a model. Calibration using acceptance data creates a new model revision and requires fresh held-out evidence for a new validation claim.

## Uncertainty and status rules

- With applicable uncertainty `U`, an upper limit passes if `value + U ≤ limit` and a lower limit passes if `value − U ≥ limit`. For a required interval both bounds must fit. A straddling interval is inconclusive and an interval wholly in the failing region fails. Use the same rule on the signed error interval `e ± U(e)` against the validation band.
- Combine documented instrument, placement, drift, repeatability, numerical and boundary-input contributions as applicable. Carry shared uncertainties or covariances through differences and derived quantities. Report expanded uncertainty, the coverage factor, and the basis for it. [NIST TN 1297 uncertainty propagation](https://www.nist.gov/pml/nist-technical-note-1297/nist-technical-note-1297-5-combined-standard-uncertainty) · [NIST TN 1297 expanded uncertainty](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-6-expanded-uncertainty)
- Keep raw data intact and retain invalid, failed, and inconclusive records with reasons. Classify engineering statements as analytical predictions, numerical results, measured observations, empirical correlations, engineering estimates, or assumptions/hypotheses. Label inferred values with the derivation. Record the baseline against which every result was evaluated.

## Automation checks

Through the documented commands, replay a nominal configuration and a valid variant, with a parameter change that is visible in geometry and reported outputs. Verify geometry and mesh IDs, metrics, pass/fail/inconclusive results, tool versions, plots, warnings, and source and input provenance. Reject an invalid configuration before mesh or solver work and preserve its failure record. Exercise timeout and restart handling with a controlled fixture and verify no job continues after cancellation. Preserve numerical failure states as well as successful results.

## M1 analytical screening record

Use the [frozen M1 analysis criteria](analysis/M1_CRITERIA.md) for V-10 and preliminary design screening. Predictive design margins, empirical correlation comparisons and verification of model implementation have separate evidence dispositions.

V-10 passed. The three benchmark errors were 0%, 0.000645%, and 0.01655%. The [independent exact series and modal replay](reviews/m1_verification.md) matched reference flow and rise within 0.00055%. The [verification run](results/m1/verification_run.txt) records the full automated tests and pipeline replay. The V-13 and V-16 M1 contributions are preliminary grid screening and the analytical stage, respectively. Flow scenarios are insufficient to serve as independent bounds for V-14.

The director's cold-cache replay exposed a V-16 diagnostic defect. The [M1 follow-up record](results/m1/verification_run.txt) preserves the reproduction and correction. Replay invalid input with an empty cache and require one parseable JSON object on stderr, exit 2, and no renderer initialization. When qualifying a future tool adapter, also exercise a noisy controlled failure and check that native tool output is available in logs and the structured diagnostic still parses.

## M2 numerical and automation record

The [frozen M2 criteria](simulation/m2/M2_CRITERIA.md) specify the benchmark boundary conditions and engineering checks used on two generic coupons. The [original condition](simulation/m2/M2_CRITERIA_INITIAL.md) and its exploratory result remain available. Both production inputs passed the native V-11 demonstration, V-12 planar numerical benchmarks and the M2 V-16 workflow checks. The [independent verification](reviews/m2_verification.md) inspected actual solids, drawings, MSH connectivity and output fields, compared a separate continuous finite-element solution, and verified replay and recovery. See [the retained run artifacts](results/m2/README.md).

The fully developed model imposes a cross-sectionally invariant velocity and fluid properties. The resulting equal inlet and outlet mass rates are a structural consistency check. M3 uses a 3D solid and channel-energy solution with separate hydraulic estimates. The [M3 criteria](simulation/m3/M3_CRITERIA.md) define the applicable convergence, benchmarks and conservation checks. A future general CFD case requires its own verification.

## M4 implementation and physical gating

See the [frozen digital criteria](hardware/m4/CRITERIA.md), [independent M4 review](reviews/m4_verification.md) and [artifact and evidence index](results/m4/README.md). M4A digital CAD and protection logic outcomes support V-03, V-05, V-11 and V-16 within their stated scope. V-06 checkout and equipment access are M4B work. Incoming hardware fit and drawing revision release belong to M4C. Physical guard reach, rotor clearance, measured flow, as-built envelope, sensor lag, actual interruption and switch-out peak remain V-03 through V-08 evidence at M5 under separate approval. Held-out acceptance and model comparisons remain M6 work.
