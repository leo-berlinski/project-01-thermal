# M2 tool adoption and numerical verification

**Requirements revision 0.2 · Native planar qualification.** Both versioned cases passed the frozen CAD, mesh, physical balance, analytical and numerical convergence checks. The reported quantities apply to generic planar benchmark coupons.

| Evidence | Contents |
| --- | --- |
| [Technical report](M2_report.pdf) · [Markdown](M2_report.md) | Methods, computed figures and comparisons, measured resource use, handoff, and 20 W risk priorities |
| [Nominal manifest](nominal/manifest.json) · [Variant manifest](variant/manifest.json) | Configuration, environment and source hashes, all output checksums and supervised stage records |
| [Nominal drawing](nominal/coupon_drawing.pdf) · [Variant drawing](variant/coupon_drawing.pdf) | Dimensioned A4 vector demonstration sheets. STEP part and assembly exports are in the same folders |
| [Nominal benchmark metrics](nominal/benchmarks.json) · [Variant benchmark metrics](variant/benchmarks.json) | Three mesh levels, reference comparisons, balances, field metadata and GCI |
| [Nominal checks](nominal/levels.csv) · [Variant checks](variant/levels.csv) | Compact CSV values for the three numerical levels |
| [CAD report](nominal/cad.json) · [Mesh report](nominal/mesh.json) | Original and reimported CAD measurements, MSH region values, physical surfaces and quality |
| [Independently reviewed recovery](automation/recovery.json) · [Release replay](automation/recovery_release.json) · [Pilot outcomes](automation/pilots.md) · [Execution and QA record](qualification_run.txt) | Explicit invalid gap diagnosis, terminated worker, checkpoint tamper refusal, successful replay and final validation |
| [Research](../../reviews/m2_research.md) · [Independent verification](../../reviews/m2_verification.md) | Primary-source options, approval-only OpenFOAM commands, and independent artifact and numerical checks |
| [Criteria revision 2](../../simulation/m2/M2_CRITERIA.md) · [Original conditions](../../simulation/m2/M2_CRITERIA_INITIAL.md) | Frozen acceptance contract and archived Dirichlet-inlet specification |
| [Reproduction guide](../../simulation/m2/README.md) | Installation, stable commands, output contracts and recovery |

The case folders contain three actual MSH files, three compact NPZ fields and five generated figures each. These are retained as numerical evidence for verification and replay. The M3 director accepted the native scope and adopted a decision-specific numerical path for the actual module. See the [active M3 package](../m3/README.md). The report citation for P. V. Danckwerts was corrected during M3. The original M2 numerical results are retained.
