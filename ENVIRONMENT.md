# Computing environment and software plan

**Revision 0.2 · Inventory date 2026-11-26.** The local host reports macOS 26.0 build `25A354` on `arm64`. Command Line Tools, Git, Clang, Make, and `uv` are present. An Autodesk Fusion application bundle was found. Its licensing, CAM, and local API behavior remain unverified. See [COMPUTE_POLICY.md](COMPUTE_POLICY.md) for measured host capacity and proposed limits.

| Component | Observed or verified |
| --- | --- |
| `uv` | 0.13.10 |
| Project Python | 3.12.16, arm64, from `.venv/bin/python` via `uv run --offline --no-sync`. `.python-version` selects 3.12. |
| Engineering libraries | NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2, and pytest 9.2.0 imported successfully. The package consistency and `uv.lock` checks passed. |
| Smoke checks | NumPy solved a 2 × 2 system, SciPy returned the analytical value of a definite integral, and Matplotlib wrote a PNG in memory with the `Agg` backend. |
| Project tests | The pytest command collected zero tests and exited with code 5. Engineering regression tests begin at M1. |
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

This comparison uses upstream documentation and release metadata. Runtime integration and reliability on this host still need an acceptance run. Select and pin the exact tool versions at the M2 tooling checkpoint.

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
| M2 | Use OpenFOAM Foundation in an ARM64 Ubuntu guest under Multipass, driven from macOS. Pin OS and solver versions after the availability and storage check. Exercise a simple native mesh, analytical benchmarks, a coupled heat transfer case, and noninteractive file transfer and cancellation. Record tool versions, region mappings, runtime, disk use, and peak memory. Provisioning requires director approval. [OpenFOAM macOS guide](https://openfoam.org/download/14-macos/) · [Mesh tools](https://doc.cfd.direct/openfoam/user-guide-v14/mesh) · [Solver modules](https://doc.cfd.direct/openfoam/user-guide-v14/solvers-modules) |
| M2–M3 | Start with native OpenFOAM mesh utilities. Use Gmsh if named CAD regions or solid/fluid interfaces are easier to preserve that way. Exercise unit conversion, patch and region names, coverage, interface pairing, and mesh validity after import. Use Python for scalar plots and optional ParaView CLI for field inspection if justified. [Gmsh](https://www.gmsh.info/) · [ParaView scripting](https://docs.paraview.org/en/v5.13.0/Tutorials/SelfDirectedTutorial/batchPythonScripting.html) |
| M4–M5 | Use paired manual records or existing instrument CSV for the minimum steady-state program. Add project-local `pyserial` for USB serial if needed and pin board-specific firmware tools only after selection. Use KiCad CLI for ERC, DRC, and manufacturing exports if a custom PCB is justified. [pySerial](https://pyserial.readthedocs.io/en/latest/shortintro.html) · [Arduino CLI](https://arduino.github.io/arduino-cli/latest/getting-started/) · [KiCad CLI](https://docs.kicad.org/10.0/en/cli/cli.html) |

No tooling was installed during M0 revision. Check free space and confirm [resource and permission limits](COMPUTE_POLICY.md) before setup.
