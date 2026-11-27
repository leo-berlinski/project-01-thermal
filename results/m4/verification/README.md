# M4A run evidence

| Record | Disposition |
| --- | --- |
| [Chief engineer release checks](release_checks.json) | All final artifact and source hashes match, both assemblies have zero nominal interference, both boot proxies clear 6.10 mm, external bench model passes its nominal check, and all 40 PDF pages were rendered. |
| [Independent audit](../../../reviews/m4_verification.md) | Accepted provisional Rev A. Separate OpenCascade import, exact part and BOM audit, electrical graph replay, independent PDF layout and scale review, and synthetic reduction replay. |
| [Variant manifest](variant_manifest.json) · [Variant audit](variant_cad_audit.json) | 0.80 mm tip clearance passed STEP/drawing pipeline. A04 underside Z becomes 21.80 mm compared with 21.60 in nominal. Large working files are retained at `.m2-work/m4-final-variant` and can be regenerated. |
| [Invalid-input manifest](invalid_manifest.json) · [Stage log](invalid_stage.txt) · [Controller log](invalid_controller.txt) | 0.95 mm input exited nonzero as expected before STEP production. The process group was stopped. |
| [Regression log](pytest.txt) · [DAQ checks](daq_check.txt) | Existing regression suite 21 passed. Specific synthetic tests cover steady/load/run-role checks, in-window fluctuations, evidence-class isolation, malformed clock inputs, calibration/held-out separation, timestamp alignment and trip reporting. |
| [Synthetic sources](synthetic_inputs/) · [Reduction](daq_synthetic/summary.json) · [Plot](daq_synthetic/thermal_runs.png) · [Cutoff](synthetic_cutoff.json) | Software demonstration with two generated high-power and one lower-power run and artificial trip trace. All series are explicitly synthetic. |

The [M4 package](../README.md) and [experiments guide](../../../experiments/README.md) provide the reproduction commands and physical evidence handoff.
