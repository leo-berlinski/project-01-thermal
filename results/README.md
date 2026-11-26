# Results and verification

## M1 · First-principles engineering

| Artifact | Contents |
| --- | --- |
| [Technical report, PDF](m1/M1_report.pdf) · [Markdown](m1/M1_report.md) | Physics, equations, research, checks, preliminary design exploration and handoff |
| [Summary](m1/summary.json) · [Run manifest](m1/manifest.json) | Reference inputs and predictions, benchmark values and errors, conservation checks and hashed provenance |
| [Geometry grid](m1/design_grid.csv) · [Sensitivity](m1/sensitivity.csv) · [Fan comparison](m1/fan_comparison.csv) | All outcomes, including out-of-domain, failed and unresolved scenarios |
| [Literature comparison](m1/published_thermal_comparison.csv) | Calculated correlation and graph-read experimental points, separately labeled |
| [Fan intersection](m1/fan_operating_point.png) · [Trade space](m1/design_trade_space.png) · [Sensitivity](m1/reference_sensitivity.png) · [Literature](m1/published_heat_transfer_check.png) | Figures from the analysis workflow |
| [Execution and QA record](m1/verification_run.txt) · [Independent verification](../reviews/m1_verification.md) | Local lock, test, replay and report checks alongside specialist findings |
| [Superseded first grid](m1/superseded_dimension_collision/README.md) | Original output retained with the verification finding that invalidated its paired geometry results |

The [reproduction instructions](../analysis/README.md) describe execution using versioned inputs. Flow, pressure and temperature results are analytical predictions. The only experimental values at this milestone are graph-read points from published work by other authors.

## M2 · Native CAD-to-simulation qualification

The [M2 package](m2/README.md) indexes the technical report, CAD and mesh artifacts, three numerical benchmarks, independent verification, and run recovery evidence. The native solver is qualified for the planar benchmark scope.
