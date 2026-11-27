# Requirements

**Revision 0.4 · 2026-11-26 · Active baseline.** The M3 director brief authorizes minimum sufficient model fidelity. Project 01 must deliver both a functional benchtop cooling demonstrator and a documented, reusable method for substantially autonomous engineering. The [0.1 archive](history/M0-0.1.md) preserves the original requirements and criteria. The [change log](DECISIONS.md#baseline-revisions) explains the revisions. Evidence IDs refer to [VERIFICATION.md](VERIFICATION.md).

## Hard constraints

Changes to these constraints or to the project's fundamental purpose, safety profile, or final deliverables require explicit director approval.

| ID | Constraint | Evidence |
| --- | --- | --- |
| HC-01 | Total incremental physical spending shall be **below USD 150**, including stock, consumed materials, parts, needed instruments, service charges, shipping, and tax. Existing tools and equipment are excluded. Forecast with contingency and reconcile actuals. | SYS-06 / V-06 |
| HC-02 | Use the existing Codex subscription and local compute. Obtain director approval before procurement, using separately billed AI APIs or paid compute, buying software, installing system-wide software, modifying files outside the repository, or materially exceeding the agreed [compute envelope](COMPUTE_POLICY.md). | Approval record and resource logs |
| HC-03 | Provide safe, guarded, low-voltage DC benchtop operation with supply current limiting, overcurrent protection, a manual heater disconnect, and hardware overtemperature protection independent of software. Director authorization is required before manufacture and any physical testing. | SYS-04, SYS-05 / V-04, V-05 |
| HC-04 | Preserve scientific integrity, traceability, and reproducibility. Label evidence types, record assumptions and uncertainty, establish criteria in advance, and retain original outcomes when a baseline changes. | Verification records, run manifests, revision history |
| HC-05 | Deliver a complete, useful build-and-test package and a reusable computing workflow and AI engineering methodology. Changes that materially reduce the [final deliverables](DELIVERABLES.md) require director approval. | ENG-02, ENG-06, ENG-07 / V-11, V-15, V-16 |
| HC-06 | Limit claims to the documented benchtop operating conditions. Flight qualification is outside project scope. | Release package and final report |

## Adaptable engineering requirements

The chief engineer can revise these objectives, numerical targets, methods, and scope within the hard constraints, using the procedure below. SYS-06 tracks a hard constraint. SYS-04 and SYS-05 contain safety-related implementation criteria that must continue to satisfy HC-03.

### Reference configuration and system targets

Use documented room-air conditions and a recorded orientation and fan command. The reference command may be full speed or another stable setting fixed before release. Define a repeatable heater-case measurement datum for `T_s` and a representative exchanger air inlet datum for `T_in`. Define `ΔT = T_s − T_in` and `Rθ = ΔT / P_h`, where `P_h` is average electrical power at the heater terminals. This is an apparent thermal resistance. Account for parasitic losses when interpreting it. Use SI internally, including kelvin for temperature differences and temperature-dependent property models.

| ID | Proposed requirement and acceptance criterion | Evidence | Gate |
| --- | --- | --- | --- |
| SYS-01 | Sustain a design-point heater load targeting 20 W and a lower load targeting 10 W at the same reference fan setting. Use expanded intervals inside 18–22 W and 9–11 W, respectively. Evaluate performance and prediction at the measured power of each run. | V-01 | M6 |
| SYS-02 | At the two independent design-point starts, operate with exchanger inlet in the 20–30 °C window and meet `T_s ≤ 70 °C` and `Rθ ≤ 2.00 K/W` on each valid run. The temperature claim applies at the observed inlet and power, with the uncertainty rules in the verification plan. | V-02 | M6 |
| SYS-03 | Fit within a 130 × 100 × 65 mm operating envelope, including fixed mounts and guards. Loose leads, external supply and detachable test fixtures are outside the envelope. | V-03 | M5 |
| SYS-04 | Use a current-limited DC supply with nominal input at or below 12 V and enforce the documented component operating limits. At the reference setting demonstrate fan and drive power ≤5 W by one separate electrical measurement during characterization. | V-04 | M5/M6 |
| SYS-05 | Inspect the protection and guarding required by HC-03. Under an approved safe trip demonstration, show that actual heater power is interrupted and remains off until deliberate reset, independent of the acquisition or control software. Set the abort and peak limits from the hazard review. The proposed initial source peak limit is 80 °C or lower if required by component ratings or exposure. | V-05 | M4/M5 |
| SYS-06 | Show an under-$150 total incremental physical cost forecast including contingency and an under-$150 final ledger, as required by HC-01. | V-06 | M4/M7 |
| SYS-07 | Record time-stamped paired source and inlet temperatures at least once per 60 s during the steady window. Record heater-terminal voltage/current or directly measured electrical power, fan setting, and run events. For stable DC, heater power readings at the start and end of the window suffice. The safety trip uses independent observation at a rate justified for the transient. | V-07 | M5/M6 |
| SYS-08 | Demonstrate expanded uncertainty ≤2 K for source temperature and source-to-inlet temperature rise and ≤5% of reading for heater power. Document sensor/reference checks, placement, range, and data reduction. Establish uncertainty using confirmed reference equipment, documented instrument characteristics, and repeatability evidence. | V-08 | M5/M6 |
| SYS-09 | Complete two independent design-point runs and one lower-load run. Report temperature rise, apparent thermal resistance, power, repeatability and uncertainty. These three runs satisfy the minimum thermal characterization. | V-09 | M6 |

Secondary measurements are outlet temperature, tachometer speed, differential pressure, and independently measured airflow. Add them when they answer a decision and the instrumentation can support the claim within budget. Air-side energy balance, multiple fan settings, extra geometries, and controlled airflow-fault trials are optional studies. If direct airflow measurement is unavailable, bound the model airflow with independent information and label it estimated or inferred. The minimum bench validation addresses thermal response.

### Engineering deliverables and validation

| ID | Proposed requirement and acceptance criterion | Evidence | Gate |
| --- | --- | --- | --- |
| ENG-01 | Deliver a scripted thermal-resistance and pressure-loss model with physical derivations, cited correlation limits, operating-point and sensitivity calculations, and automated analytical checks. | V-10 | M1 |
| ENG-02 | Generate two parameter variants as valid solids with a repeatable CLI workflow. Release editable parametric source, component and assembly CAD and STEP, and manufacturing-ready PDF drawings with editable or regenerable drawing source. Use [the mechanical release checklist](DELIVERABLES.md) and record any human CAD or drawing intervention. | V-11 | M3/M4 |
| ENG-03 | Deliver reproducible numerical conjugate heat transfer sufficient for the design decisions, with independently checked analytical references and mesh, conservation and convergence evidence. Use the M2 planar CFD qualification within its stated scope. | V-12 | M2/M3 |
| ENG-04 | Use a deterministic constrained sweep or optimizer. Initially screen at least 12 candidates across at least two geometry variables with inexpensive models. Compare a baseline and shortlisted candidate with verified decision-specific numerical heat transfer and document performance, manufacturability, uncertainty, and cost tradeoffs. | V-13 | M3 |
| ENG-05 | Compare frozen analytical and numerical thermal predictions at two held-out operating points using the measured conditions and documented flow inputs. Report the model-agreement criteria and limitations in [VERIFICATION.md](VERIFICATION.md). Preserve inconclusive and discrepant results. | V-14 | M6 |
| ENG-06 | Reproduce the selected numerical case, benchmark summaries, and bench plots from versioned inputs. Release the scientific report, manufacturing and operating manual, methodology assessment, and evidence-indexed as-built package in [DELIVERABLES.md](DELIVERABLES.md). | V-15 | M7 |
| ENG-07 | Deliver a small set of documented CLI commands that takes versioned parameters through geometry generation and checks, mesh, analytical and numerical execution, extraction, requirements evaluation, logs, plots, and structured reporting. Demonstrate unattended regeneration and traceable failure handling on a representative nominal case, a parameter variant, and invalid input. | V-16 | M1–M4/M7 |

M4 adopted the documented longitudinal-envelope and staged-release revision before detailed evaluation. See the [0.3 archive](history/M3-0.3-M4-change.md) and [M4A criteria](hardware/m4/CRITERIA.md).

## M1 and M2 evidence disposition

ENG-01 is satisfied by the [M1 analytical package](results/README.md) under V-10. The M1 contribution to ENG-07 is complete. The [decision log](DECISIONS.md#m1-execution) records retaining the 0.2 criteria based on nominal feasibility and adverse-case findings. Later ENG-04 screening and confirmation, V-14 validation, and the SYS acceptance gates retain their existing criteria.

The [M2 package](results/m2/README.md) satisfies the generic CAD demonstration for V-11 and the planar benchmark stage of ENG-03/V-12. It extends ENG-07/V-16 with verified nominal, variant, invalid-input and recovery runs. ENG-02 release documentation remains M4 work. M3 applies revision 0.3 decision-specific verification to the actual design. The [M2 benchmark change record](DECISIONS.md#m2-execution) preserves the original inlet trial and revised frozen conditions. M2 retained the revision 0.2 thresholds for its qualification.

## M4 evidence disposition

The [provisional Rev A package](results/m4/README.md) and [independent verification](reviews/m4_verification.md) pass the M4A digital portions of ENG-02 and ENG-07, including nominal CAD correspondence, the parameter variant, invalid-input rejection and bench software replay. ENG-02 manufacturing authorization follows incoming inspection and final interface release at M4C. The exact landed V-06 forecast is due at M4B, and the physical evidence and held-out validation gates retain their listed criteria.

## Delegated implementation decisions

The engineering team chooses parameters and geometry, components and sensors, CAD and solver versions, meshing and modeling methods, acquisition and analysis methods, optimization objectives, and experiment details consistent with the approved safety profile and deliverables. Use the [decision log](DECISIONS.md) for consequential tradeoffs. Routine reversible details can live with their implementation.

## Requirements revision procedure

1. Keep the stable requirement ID and archive its previous text and associated verification criteria before a substantive change. Add a dated revision entry in [DECISIONS.md](DECISIONS.md), with prior and new criteria, technical or resource rationale, cited evidence, and alternatives considered.
2. Assess effects on connected requirements, safety, budget, verification, task dependencies, and release artifacts. Identify affected runs and designs that need repetition or review. Escalate changes covered by the hard constraints.
3. Update the current requirement, architecture, verification plan, roadmap, and status together. Freeze the revised criteria before evaluating a design or collecting acceptance data under them.
4. Retain every earlier result against the revision actually used. Label new evidence with the new revision and distinguish repeated work from comparisons to historical findings.
