# M4A detailed engineering and manufacturing package

**Rev A · Requirements 0.4 · M4A digital gate passed · 2026-11-26.** The fixed nominal module is 127.4 × 92.8 × 63.0 mm. The Wakefield SKV606021-AL and Delta AFB0612SH-AF00 remain selected. A transverse Ohmite HS50 mounts to the foundation. The cost forecast is **USD 149.12 including USD 7 contingency**, conditional on a qualified existing enclosure, calibrated equipment and shop access at zero added cost, shared stock, and verified landed checkout. Start with the [director release and equipment checklist](../../hardware/m4/RELEASE.md) and the [procurement basis](../../hardware/m4/PROCUREMENT.md).

| Artifact | Open first | Release state |
| --- | --- | --- |
| Technical report | [M4 engineering report](publication/M4_technical_report.pdf) | Digital report. Calculated and forecast evidence. |
| Build manual | [Illustrated shop and bench manual](publication/M4_build_manual.pdf) · [part-by-part shop traveler](../../hardware/m4/MANUFACTURING.md) | Instructions for post-approval work. |
| Mechanical fabrication drawings | [21 custom part sheets](production/Manufacturing_drawings.pdf) · [3 assembly sheets](production/Assembly_drawings.pdf) | Provisional at M4C, except the stated bench fixture drawing candidates pending director release. |
| CAD and interchange | [Editable source and input](../../cad/m4/) · [module STEP](production/step/P01-000.step) · [module on stand STEP](production/step/P01-001.step) · [part STEP files](production/step/) | Digital nominal geometry. Supplier proxies, sheet radii and mesh idealizations documented. |
| Electrical and wiring | [Three electrical sheets](publication/Electrical_drawings.pdf) · [electrical definition](../../hardware/m4/ELECTRICAL.md) · [51-wire point-to-point list](../../hardware/m4/wire_list.csv) · [external bench enclosure fit STEP](publication/bench_step/P01-E00.step) · [external part STEPs](publication/bench_step/) | M4C hardware fit and M5 test gates. |
| Procurement | [Exact procurement entries and stock allowances](../../hardware/m4/bom.csv) · [USD forecast and limits](../../hardware/m4/PROCUREMENT.md) | Conditional at M4B. Obtain exact cart, access and authorization. |
| Fit inspection | [Incoming inspection record guidance](../../hardware/m4/INCOMING.md) · [director gate checklist and Fusion guide](../../hardware/m4/RELEASE.md) | M4C receiving and fabrication authorization procedure. |
| Experimental planning | [Commissioning and validation protocol](../../hardware/m4/COMMISSIONING.md) · [DAQ and uncertainty plan](../../hardware/m4/DAQ.md) · [acquisition / reduction CLI](../../experiments/README.md) | Proposed supervised M5 and frozen M6 procedures. |
| Calculations and checks | [Detailed CAD/clearance audit](production/cad_audit.json) · [rotated-footprint/stack sensitivity](thermal_sensitivity.json) · [M4A frozen checks](../../hardware/m4/CRITERIA.md) · [run verification](verification/README.md) | Digital CAD and engineering estimates. Software examples are labeled synthetic. |
| Independent review | [Manufacturer and purchasing research](../../reviews/m4_research.md) · [independent verification](../../reviews/m4_verification.md) | Specialist gate record. |
| Reproduction | [CAD manifest](production/manifest.json) · [publication manifest](publication/manifest.json) | Version, file/source hash, output location and bounded run records. |

## Physical dependencies

In M4B the director confirms bench supplies, actual covered E02 stock, logger and references, fast isolated trip channels, two meters/current path, independently calibrated flow or a supported fallback, stock and shop/printing process. Actual landed costs and fees must remain below $150 including contingency. In M4C confirm stock sink bores/tool access, real tip gap and heater/boots, fan stack and local switch/bracket fit, then release the changed drawings. Guard reach, actual low-voltage current interruption, sensor lag and cutoff rearm, installed airflow, bypass, joint resistance and high-load repeatability are physical evidence. Preserve the documented test approvals and M5 stop criteria.

The original M3 combined-adverse result is 70.96 °C at 22 W. The M4 transverse-footprint plus extra-stack scenarios predict 72.04–75.67 °C at the retained adverse airflow, compared with 50.20–53.51 °C at the retained nominal M3 flow and 20 W. These calculations motivate independent airflow and contact measurements. Neither prediction series incorporates measurements of the installed revised duct and guards. Twenty-two watts stays computational.

## Regeneration

From repository root use the existing pinned uv-created environment. No external analysis packages or system tools were installed for M4. Use one numerical thread and a new repository output path per attempt. The 16 GiB exception applied only during M4A CAD, PDF and test runs. Before any later use, check the applicable resource policy and at least 20 GiB free unless the director expressly extends the exception. The M4A controller below enforces the M4A floor and records the observed free space.

```sh
export UV_CACHE_DIR=.venv-m2-cache
export XDG_CACHE_HOME="$PWD/.m2-work/cache"
export MPLCONFIGDIR="$PWD/.m2-work/cache/matplotlib" MPLBACKEND=Agg
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv run --offline --no-project --active --python .venv-m2/bin/python -- python -m cad.m4 --output .m2-work/m4-cad-replay
uv run --offline --no-project --active --python .venv-m2/bin/python -- python -m simulation.m4_sensitivity .m2-work/m4-thermal-replay.json
uv run --offline --no-project --active --python .venv-m2/bin/python -- python -m hardware.m4.publication .m2-work/m4-cad-replay .m2-work/m4-publication-replay
uv run --offline --no-project --active --python .venv-m2/bin/python -- python -m cad.m4 --config cad/m4/variant.json --output .m2-work/m4-variant-replay
uv run --offline --no-project --active --python .venv-m2/bin/python -- python -m cad.m4 --config cad/m4/invalid.json --output .m2-work/m4-invalid-replay
```

Expect the last command to reject the 0.95 mm tip gap with a nonzero exit. The publication input is the nominal thermal sensitivity JSON in this directory. The replay writes a comparable sensitivity JSON to a separate path without replacing archived evidence. The [experiments guide](../../experiments/README.md) reproduces synthetic data normalization, merges, verification and figures. PDF visual QA used the bundled PDFium renderer. Source and file manifests distinguish drawing source changes from as-received hardware revisions. If interrupted, inspect the manifest and stage log before proceeding. A non-passed stage can be rerun at a new path while preserving the earlier output. See the [pilot records](pilots.md) and [status](../../STATUS.md) for release recovery.
