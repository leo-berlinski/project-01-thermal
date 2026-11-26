# Project 01 native specialist smoke test

**2026-11-26 · M0 revision 0.2 proposal · Pass with a transcript display discrepancy.** Both named custom roles completed their document reviews in parallel native sessions in Codex desktop. The engineering findings are inputs for later work. This test established no hardware readiness or engineering acceptance result.

## Execution record

The chief engineer read [AGENTS.md](../AGENTS.md) and [AGENT_WORKFLOW.md](../AGENT_WORKFLOW.md) and selected the two named role types through the native `collaboration.spawn_agent` tool. Each spawn returned a child path, and the native inventory showed both children `running` at the same time. After both final reports arrived, the inventory showed both `completed`. Each child reported receiving its custom specialist instructions. The spawn calls used the configured role types without model or reasoning overrides.

| Native role and session | Assignment | Completion |
| --- | --- | --- |
| [`researcher`](../.codex/agents/researcher.toml), `/root/researcher` | Review REQUIREMENTS.md and ARCHITECTURE.md. Identify three questions for future M1 work, why each matters, and the evidence needed. | `completed`. Returned all three questions and confirmed that both input hashes matched. |
| [`verifier`](../.codex/agents/verifier.toml), `/root/verifier` | Independently review REQUIREMENTS.md and VERIFICATION.md against the existing proposed criteria. Identify three potential problems, their significance, and a way to resolve or investigate each. | `completed`. Returned all three findings, including two illustrative arithmetic checks, and confirmed that both input hashes matched. |

The verifier reported that its inherited transcript displayed its spawn call as `aborted`. The chief engineer's native spawn result returned `/root/verifier`, the inventory showed the child running, and the completed entry contained its final report. The cause of the display discrepancy was unverified. Both named role selections and file reads succeeded without configuration changes or a fallback launch.

Both children reported zero file edits and zero further agents. The chief engineer compared worktree status and hashes for the reviewed inputs and local role files before and after the sessions, before writing this report. The specialist read-only check passed. The chief engineer recorded the result here and linked it from [STATUS.md](../STATUS.md).

### Input provenance

Both assignments used revision 0.2 as proposed, with working-tree HEAD `656bd59b891d566feec5ff7be42308969db6eade`.

| Reviewed document | Working-tree Git blob |
| --- | --- |
| [REQUIREMENTS.md](../REQUIREMENTS.md) | `162e421067b94852bd03ddaaf3f1bbcb7dcd2740` |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | `22e793a88fdaf45f13fd151a2f269e7f8ebd344d` |
| [VERIFICATION.md](../VERIFICATION.md) | `c02e1075bff9cca99907ec1c205f100d79f1a085` |

## Researcher questions for M1

1. **What installed airflow can the reference fan deliver within the 5 W fan-and-drive limit?** The fan/system operating point sets cooling capacity, and bypass can leave the fins under-supplied even at adequate total duct flow. Use manufacturer pressure–flow and electrical input data at the intended voltage and command, with bounded losses for the duct, guards, contractions, fin passages, and bypass gaps. Derive separate ranges for total and through-fin flow independently of the held-out temperatures. [Physical interfaces and models](../ARCHITECTURE.md#physical-interfaces-and-models) · [SYS-03, SYS-04, and ENG-05](../REQUIREMENTS.md#adaptable-engineering-requirements)
2. **Which thermal resistances and parasitic paths control the margin to the thermal limits?** Contact resistance and base spreading can keep the heater case hot. Heat escaping through the mounts, leads, or exposed surfaces can lower the apparent resistance and mask weak exchanger performance. Use material properties, path dimensions, contact conductance evidence for the intended interface thickness and preload, and bounds for parasitic losses. Apply a steady energy balance and sensitivity analysis at the specified datums across plausible inlet temperature, heater power, and airflow, and evaluate both SYS-02 limits. [Physical interfaces and models](../ARCHITECTURE.md#physical-interfaces-and-models) · [SYS-01 and SYS-02](../REQUIREMENTS.md#reference-configuration-and-system-targets)
3. **Where are reduced-order correlations reliable enough to rank fin geometries?** Fin spacing changes convection and pressure loss together. A correlation outside its geometry, entrance-length, flow-regime, or thermal-boundary-condition limits can reverse a ranking. Compare expected Reynolds numbers, aspect ratios, and development lengths with primary correlation data. Check the implementation against the slab and parallel-plate references using the planned 1% M1 criterion, and use geometry-relevant published data and correlation sensitivity to assess ranking robustness. [ENG-01 and ENG-04](../REQUIREMENTS.md#engineering-deliverables-and-validation) · [Analytical and numerical verification](../VERIFICATION.md#analytical-and-numerical-verification)

## Verifier findings

1. **The cutoff demonstration needs a basis for bounding the protected peak temperature.** The cutoff sensor, heater-case probe, and hottest protected location may differ. Sensor lag and heat redistribution can put the actual peak between samples or after interruption. For M4 readiness, define the protected locations and limits, justify sensor placement, response time, and observation rate through cooldown, and carry those into the authorized commissioning procedure. Observe heater-terminal power and relevant temperatures, including the peak, continued interruption, and deliberate reset. [HC-03 and SYS-05](../REQUIREMENTS.md#hard-constraints) · [V-05 and bench program](../VERIFICATION.md#minimum-bench-program)
2. **Guarded thermal acceptance requires measurable margin.** At 20 W, with independent rise and power errors, a common coverage factor, and the SYS-08 maximum expanded uncertainties of 2 K and 5%, first-order propagation gives `U(Rθ) ≈ hypot(2/20, 0.05 × Rθ)` in K/W. The guarded 2.00 K/W limit then admits an observed resistance of about 1.86 K/W or lower, equivalent to a rise of about 37.3 K. With 2 K source uncertainty, the guarded 70 °C limit admits a source reading of 68 °C or lower. These illustrative margins depend on the stated assumptions. Use margin in screening and replace the example with the actual instrument, placement, and covariance budget before build release. [SYS-02 and SYS-08](../REQUIREMENTS.md#reference-configuration-and-system-targets) · [V-02 and uncertainty rules](../VERIFICATION.md#uncertainty-and-status-rules)
3. **A credible installed-flow interval can still leave held-out validation inconclusive.** V-14 requires the entire prediction error interval to fit the tolerance. With an illustrative tolerance of ±4 K and 2 K of remaining symmetric expanded error uncertainty, the flow-driven prediction span can be at most 4 K even with perfect centering. Before freezing validation inputs, propagate an independently justified installed-flow interval through both models at both loads. If it prevents a decision, investigate a tighter independent bound or an affordable airflow measurement. Preserve an inconclusive result when the evidence cannot resolve agreement. [ENG-05](../REQUIREMENTS.md#engineering-deliverables-and-validation) · [V-14 thermal comparison](../VERIFICATION.md#thermal-comparison-with-models)

The chief engineer reproduced the verifier's illustrative results. Solving `Rθ + hypot(0.10, 0.05 × Rθ) = 2.00` gives 1.863325 K/W, and `2 × (4 − 2)` gives the centered 4 K span. No measured or simulated project performance was used for these checks.

## Chief engineer disposition

- Both reviews identify installed flow as a common dependency. The researcher specifies the evidence to bound total and through-fin flow. The verifier adds a decision criterion for whether the propagated range is narrow enough for V-14 at both loads. Carry both into future work when M1 is authorized.
- The researcher identifies which thermal paths govern predicted margin. The verifier estimates how uncertainty can consume that margin in acceptance. Carry the existing guard rules into later screening and revisit the margin when the instrument and placement uncertainty budget is available.
- The findings are complementary, with no substantive disagreement. The researcher addresses correlation validity for geometry ranking. The verifier adds a separate cutoff observation issue for the M4 hazard review and M5 commissioning.

The test ended after the two reports were consolidated. Requirements and verification criteria were held fixed, and M1 remains deferred.
