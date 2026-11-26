# M2 native CAD-to-simulation qualification

The milestone qualifies a generic, planar steady CHT verification workflow. See [the frozen criteria](M2_CRITERIA.md), [technical report](../../results/m2/M2_report.pdf), [results index](../../results/m2/README.md) and [independent verification](../../reviews/m2_verification.md). The run contract covers two rectangular domains and invariant span. General three-dimensional design CFD requires a separate qualification.

## Install the isolated M2 environment

From the project root on macOS ARM64 with working local Python 3.12 and uv. The qualified host used Python 3.12.16 and uv 0.13.10. Reuse the M1 interpreter to make a separate environment. The original environment and root lock stay intact. Ensure at least 20 GiB remains free after allowing for the environment and wheel cache. The first dependency fetch needs permitted access to official PyPI. Subsequent installation can use an existing complete local cache.

```sh
export UV_CACHE_DIR="$PWD/.venv-m2-cache"
export UV_PYTHON_DOWNLOADS=never
uv venv --python "$PWD/.venv/bin/python" .venv-m2
uv pip sync --require-hashes --python .venv-m2/bin/python \
  --index-url https://pypi.org/simple simulation/m2/requirements-macos-arm64-py312.txt
uv pip check --python .venv-m2/bin/python
```

For an offline reinstall use the same sync command with `--offline`. To regenerate the hash lock after deliberate dependency changes, use `uv pip compile --python .venv-m2/bin/python --generate-hashes --no-emit-index-url -o simulation/m2/requirements-macos-arm64-py312.txt simulation/m2/requirements.in`. The standalone report uses `pdftoppm` from the existing bundled Poppler to embed the drawing and render QA pages. The pipeline itself uses the pinned Python environment only.

## Run the demonstrations

Always run from the repository root. Operational output and scratch roots are `results/m2` and `.m2-work`. Cumulative storage reporting covers those roots. Use a new output subdirectory each time. Within a run, the CLI carries exact versioned input bytes through separately supervised CAD, Gmsh, solution and figure stages.

```sh
.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_v1.json .m2-work/replay/nominal
.venv-m2/bin/python -m simulation.m2 run simulation/m2/configs/coupon_variant_v1.json .m2-work/replay/variant
.venv-m2/bin/python -m simulation.check_m2_recovery .m2-work/recovery-check
.venv-m2/bin/python -m unittest -v simulation.check_m2_qualification
.venv-m2/bin/python -m simulation.render_m2
```

The report command reads the retained nominal and variant bundles and generates the PDF and Markdown alongside them. To build from replays, put both replay directories under one parent using the names `nominal` and `variant`, then use `python -m simulation.render_m2 --results PATH` with the M2 interpreter. Report prose describes the two archived inputs. Timings and memory are measured from the supplied manifests and can vary.

## Interfaces, checks and recovery

- Configuration version 1 names the geometry, material properties, boundaries, cell schedule and case ID. SI input bounds and the Péclet and cell limits are validated before CAD. CAD stores dimensions in millimeters with STEP metadata. Gmsh explicitly imports in meters.
- The CAD stage yields three component and two assembly STEP files and a dimensioned drawing. The mesh stage imprints the shared surface and exports three MSH grids. The solver reopens each MSH and verifies the complete hex and named quad handoff before finite-volume assembly. Within the restricted Cartesian workflow, `simulation.m2.mesh.read_mesh(case, path, multiplier)` is the import adapter for compatible external MSH 4.1 files. Its full topology and boundary contract applies equally to supplied files.
- Each case publishes `manifest.json` after success. `run_state.json` retains completed checksums and failed attempts. Each attempt contains command output, a wall budget, peak sampled group RSS and CPU time where observable, and an exit reason. Five figures, structured metrics and three compact NPZ fields support review. Mesh and solver artifacts are small enough to retain.
- A timeout or interruption stops the stage process group. For an ordinary failed/interrupted stage, address its log and preflight cause, then rerun the original command with `--resume` and the same output path. Resume checks the inputs, tools, source and completed artifact hashes. It resumes at a stage boundary. If a source/configuration change is needed or the old output is corrupt, preserve the old run and start a new output folder. Replacing a corrupted checkpoint with its verified original enables validated resumption. Do not resume an invalid input directory.
- For the recovery fixture, the documented command intentionally terminates a parent and child, checks the heartbeat stops, corrupts an isolated copy of the STEP checkpoint, checks refusal, restores it, and confirms all recovered hashes against the archived nominal outputs. Add `--evidence PATH` to write a compact evidence JSON.
- A repository-local lock permits one supervised engineering campaign at a time. Numeric and Gmsh threads are capped at one. Group-specific macOS enumeration works inside the sandbox. The budgets are 60 s per stage, 300 s per case across recorded attempts, 4 GiB sampled stage RSS, 512 MiB per run, and 2 GiB across the supported output roots. The workflow uses stage checkpoints because the numerical solve finishes in seconds. Logs can expose short-lived peaks only if the 40 ms sampler observes them.
- Fixed STEP/PDF metadata and deterministic numerics support artifact replay. Run state, elapsed usage, log paths and absolute command arguments are runtime provenance and need not be byte-identical. Direct use of the uv-created M2 interpreter selects the intended environment. An ordinary root `uv run` without `UV_PROJECT_ENVIRONMENT="$PWD/.venv-m2"` can select M1.

## Fusion and general CFD

For Fusion handoff, use the recorded millimeter assembly STEP and standalone drawing. In Fusion, open the local STEP and inspect the two bodies, placement, gap, length and span against the drawing. A desktop session and any sign-in, license or CAM steps require a person. Fusion geometry import and CAM eligibility have documentary support, with the local account and actual import remaining unverified. The editable project feature definition is this Python source. See [Autodesk supported file formats](https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/TPD-SUPPORTED-FILE-FORMATS.htm) and [the specialist handoff](../../reviews/m2_research.md#fusion-shop-handoff).

The [installation proposal](../../reviews/m2_research.md#candidate-approval-scope-and-commands) gives exact official-source commands, hashes and allocations for the OpenFOAM Foundation v14 path. The M3 director deferred general CFD. Any future general solver provision or qualification requires separate review and director approval. The native mesh uses MSH 4.1. The proposed Foundation converter handoff uses separately generated and verified MSH 2.2 with globally unique physical IDs.
