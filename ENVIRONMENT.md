# Computing environment and software plan

**Revision 0.2 · Inventory date 2026-11-26.** The local host reports macOS 26.0 build `25A354` on `arm64`. Command Line Tools, Git, Clang, Make, and `uv` are present. An Autodesk Fusion application bundle was found. Its licensing, CAM, and local API behavior remain unverified. See [COMPUTE_POLICY.md](COMPUTE_POLICY.md) for measured host capacity and proposed limits.

| Component | Observed or verified |
| --- | --- |
| `uv` | 0.13.10 |
| Project Python | 3.12.16, arm64, from `.venv/bin/python` via `uv run --offline --no-sync`. `.python-version` selects 3.12. |
| Engineering libraries | NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2, and pytest 9.2.0 imported successfully. The package consistency and `uv.lock` checks passed. |
| Smoke checks | NumPy solved a 2 × 2 system, SciPy returned the analytical value of a definite integral, and Matplotlib wrote a PNG in memory with the `Agg` backend. |
| Project tests | The initial M0 command collected zero tests. The M2 recheck passed all 21 M1 regression tests. |
| Additional tools | No OpenFOAM solver, Multipass, Gmsh, FreeCAD, ParaView, Docker, Podman, KiCad CLI, or Arduino CLI executable was identified on `PATH`. Fusion was the only relevant engineering application found in the inspected Applications directories. |

Replay the inventory checks from the repository root with the existing `.venv`. Cache paths stay inside it.

```sh
export UV_CACHE_DIR="$PWD/.venv/.uv-cache"
export MPLCONFIGDIR="$PWD/.venv/.matplotlib-cache"
export MPLBACKEND=Agg
uv lock --check --offline
uv pip check --python .venv/bin/python
uv run --offline --no-sync python - <<'PY'
from io import BytesIO

import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import quad

assert np.allclose(np.linalg.solve([[2, 0], [0, 4]], [2, 8]), [1, 2])
assert abs(quad(lambda x: x**2, 0, 1)[0] - 1 / 3) < 1e-12
plt.plot([0, 1], [0, 1])
with BytesIO() as output:
    plt.savefig(output, format="png")
    assert output.getvalue().startswith(b"\x89PNG\r\n\x1a\n")
PY
uv run --offline --no-sync python -m pytest -q -p no:cacheprovider
```

## Programmatic CAD options

This original option comparison uses upstream documentation and release metadata. The selected versions and executed M2 qualification are recorded below.

| Candidate | Fit and qualification needed |
| --- | --- |
| **build123d · preferred** | Standalone Python over OpenCascade generates parametric solids and positioned assemblies. The stable API documents STEP import/export, hidden-line projection, and SVG output. The 0.13.0 dependency specification lists OCP 8.0, for which matching CPython 3.12 macOS ARM64 wheels are published. Verify all transitive dependencies under the locked project environment, repeated validity, and STEP reimport. This path keeps design, export, and drawing source in code. [Release dependencies](https://raw.githubusercontent.com/gumyr/build123d/v0.13.0/pyproject.toml) · [ARM64 kernel wheel](https://pypi.org/project/cadquery-ocp-novtk/8.0.1.1.0/) · [Projection API](https://build123d.readthedocs.io/en/stable/direct_api_reference.html) · [STEP and SVG API](https://build123d.readthedocs.io/en/stable/import_export.html) |
| **CadQuery · scripted fallback** | Standalone Python/OpenCascade with parametric solids, assemblies and STEP exports. Candidate OCP releases include native Python 3.12 ARM64 wheels. CadQuery provides SVG export, but it still needs the dimensioned drawing and PDF workflow. Check its own dependency resolution and round-trip behavior. Switching kernels is unlikely to cure a defect shared by the OpenCascade versions in use. [CadQuery installation](https://cadquery.readthedocs.io/en/stable/installation.html) · [Assembly and export reference](https://cadquery.readthedocs.io/en/stable/classreference.html) · [Example ARM64 kernel wheel](https://pypi.org/project/cadquery-ocp/7.9.3.1.1/) |
| **FreeCAD · alternative for drawings and editing** | Upstream publishes a native ARM64 application with a bundled Python runtime. Script FreeCAD documents and use TechDraw sheets and views. The project documents PDF export through `TechDrawGui`. Test a macro or console run and PDF output on this Mac before assuming it works unattended or with the project's Python interpreter. [FreeCAD releases](https://github.com/FreeCAD/FreeCAD/releases/) · [FreeCAD scripting manual](https://www.freecad.org/manual/a-freecad-manual.pdf) · [TechDraw PDF API](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDrawGui_API.md) |
| **Autodesk Fusion API · shop handoff and bounded fallback** | Autodesk documents in-app Python automation, parameterized solids and STEP exports, and PDF export of an active drawing. Drawing creation APIs are documented as preview. Use Fusion for CAD inspection and CAM preparation, or a recorded in-app step if justified. Its documented workflow does not establish an unattended native CLI. Treat sign-in, license entitlements, GUI intervention, and preview API stability as dependencies. [Script workflow](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/WritingDebugging_UM.htm) · [Parameter and STEP example](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SetParametersFromACsvFileAndExportToSTEP_Sample.htm) · [Drawing creation](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/drawing_DrawingManager_createDrawing.htm) · [PDF export](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ExportPDFSample_Sample.htm) |

### Drawing and geometry adoption tests

- At M2, try a generic two-part artifact with two parameter sets from the CLI. Generate valid closed component solids and a positioned assembly, reimport STEP and compare units, solid count, dimensions, and identifiable interfaces. Exercise one geometry-to-mesh interface transfer and check patch labels and coverage. Repeat from recorded inputs in the pinned environment. This test qualifies tools before project design depends on them.
- Prefer model-driven orthographic views and sections with visible and hidden lines, dimension anchors driven by geometry, and explicit drawing data for tolerances, finish, and materials. Generate a regenerable SVG sheet and vector PDF. build123d documents model-derived drawings to SVG and its stable projection/export API provides the underlying primitives. Validate the version selected for every used feature. Inkscape's command-line SVG-to-PDF export is a candidate renderer, subject to installation approval. Check PDF scale and units, section clarity, notes, fonts, and model/STEP agreement when a parameter changes. [build123d technical drawing example](https://build123d.readthedocs.io/en/latest/tutorials/bracket_drawing.html) · [Inkscape CLI export](https://wiki.inkscape.org/wiki/Using_the_Command_Line)
- If that route fails the M2 screen, compare CadQuery with the same drawing template and FreeCAD TechDraw. If a human action remains necessary, record the exact step, why it is needed, and its inputs and outputs. Isolate it to release preparation. Keep routine geometry, meshing, and simulation CLI-driven. Review the resulting drawings against the [mechanical release checklist](DELIVERABLES.md).

## Modeling, simulation, and acquisition tools

| Gate | Proposed path and release checks |
| --- | --- |
| M1 | Use the existing `uv` environment, NumPy, SciPy, Matplotlib, and pytest. Add the analytical workflows and checks before external tool provisioning. |
| M2 | The authorized native toolchain executed both variants and the frozen slab, flow and CHT benchmarks. Separate worker processes isolate CAD, meshing, solving and plotting. See the [results and dispositions](results/m2/README.md). |
| M3 | Propose OpenFOAM Foundation v14 (20261008) on Ubuntu 24.04 LTS ARM64 through Multipass 1.17.2. Qualify general CFD, mesh transfer, separate zones and cancellation inside the guest after separate approval. Matplotlib is available for automated figures. ParaView CLI remains a documentary option for larger outputs. [Official Foundation guide](https://openfoam.org/download/14-macos/) · [Exact proposal](reviews/m2_research.md#candidate-approval-scope-and-commands) |
| M4–M5 | Use paired manual records or existing instrument CSV for the minimum steady-state program. Add project-local `pyserial` for USB serial if needed and pin board-specific firmware tools only after selection. Use KiCad CLI for ERC, DRC, and manufacturing exports if a custom PCB is justified. [pySerial](https://pyserial.readthedocs.io/en/latest/shortintro.html) · [Arduino CLI](https://arduino.github.io/arduino-cli/latest/getting-started/) · [KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html) |

No tooling was installed during M0 revision. Check free space and confirm [resource and permission limits](COMPUTE_POLICY.md) before setup.

## M2 qualified native toolchain

Observed on Apple M3, macOS 26.0 build 25A354, arm64, with uv 0.13.10 and CPython 3.12.16. The existing M1 Python and root `uv.lock` remain in service. The [separate M2 package lock](simulation/m2/requirements-macos-arm64-py312.txt) specifies exact dependency versions and hashes.

| Installed project-local tool | Executed qualification |
| --- | --- |
| build123d 0.13.0, OCP 8.0.1.1.0 | Two solid/assembly variants, ten STEP round-trips with actual units and geometry checks |
| ReportLab 4.5.1 | Two model-driven dimensioned A4 vector drawings and the M2 technical report |
| Gmsh 4.15.2 | STEP import and imprinted multi-region MSH 4.1 volumes with conformal named interfaces |
| NumPy 2.5.5, SciPy 1.18.1 | Three frozen planar numerical cases for each input and refinement level |
| Matplotlib 3.11.2 | Noninteractive CAD illustrations, mesh visualization, numerical contours and comparisons |
| psutil 7.2.2 and macOS libproc | Resource sampling, targeted group termination and checked restart |
| Existing bundled Poppler | QA renders of the final drawing PDFs and technical report |

CadQuery, FreeCAD and ParaView were assessed from upstream documentation. The discovered Fusion desktop bundle was assessed for file compatibility. General CFD and CHT through OpenFOAM, in-app Fusion import, CAM and the external candidates have documentary status. See the [research notes](reviews/m2_research.md) and [native reproduction commands](simulation/m2/README.md).
