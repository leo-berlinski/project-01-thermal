# Project 01 - Avionics Thermal Management

This was mainly a project in trying to see how far AI could go in engineering a small, but functional, component. I used three agents (each GPT 6.2 Sol) to research the problem, identify suitable components, make the CAD & manufacturing drawings, write an instruction manual, and run simulations to verify the functionality of the part. I occasionally gave it some feedback, but from here on out, everything is AI-driven. I know I'm pretty behind the curve, but I'm trying to learn more! No custom harness was used; everything through the Codex app and VSCode.

<img width="449" height="398" alt="image" src="https://github.com/user-attachments/assets/80be7ac8-3988-4985-ac72-ccee683edee5" />


Project 01 has two equal objectives. Build and characterize a low-voltage aerospace-adjacent cooling demonstrator and develop a reusable, substantially autonomous AI engineering method. The physical concept is a resistive heater surrogate coupled to a compact, ducted forced-air exchanger. The computational work spans first-principles models, parametric CAD, dimensioned drawings, numerical heat transfer, optimization, and reproducible comparison with bench data.

## Start here

**M4 detailed build package** · [Engineering outputs and reproduction](results/m4/README.md) · [Director release and equipment checklist](hardware/m4/RELEASE.md).

| File | Purpose |
| --- | --- |
| [STATUS.md](STATUS.md) | Active revision, evidence, blockers, and next actionable task |
| [AGENTS.md](AGENTS.md) | Operating principles, roles, permissions, and engineering standards |
| [AGENT_WORKFLOW.md](AGENT_WORKFLOW.md) | Specialist assignments, configuration, director controls, and live smoke test |
| [REQUIREMENTS.md](REQUIREMENTS.md) | Hard constraints, adaptable targets, implementation authority, and change control |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System interfaces, engineering workflow, physical budget, and electronics decision |
| [TASKS.md](TASKS.md) | Work packages, milestones, and completion criteria |
| [VERIFICATION.md](VERIFICATION.md) | Evidence map, benchmarks, bench comparison, uncertainty, and pipeline tests |
| [ENVIRONMENT.md](ENVIRONMENT.md) | Measured software inventory, CAD alternatives, and solver and drawing adoption tests |
| [COMPUTE_POLICY.md](COMPUTE_POLICY.md) | Host capacity, local workload limits, logging, and recovery |
| [DELIVERABLES.md](DELIVERABLES.md) | Release checklists, technical report, operating manual, and methodology |
| [DECISIONS.md](DECISIONS.md) | Decisions, rationale, change impacts, and [archived 0.1 baseline](history/M0-0.1.md) |

The [M1 report and evidence](results/README.md#m1--first-principles-engineering) document the first-principles milestone. The [M2 package](results/m2/README.md) documents verified native CAD, mesh and planar CHT. The [M3 design package](results/m3/README.md) contains the selected cooling module, alternatives, verified numerical models, STEP and preliminary build handoff. Reproduce each milestone with the [M1 analysis](analysis/README.md), [M2 toolchain](simulation/m2/README.md) and [M3 workflow](simulation/m3/README.md) commands.

## Repository layout

| Path | Contents |
| --- | --- |
| [`analysis/`](analysis/) | Derivations, analytical models, sweeps, and optimization |
| [`cad/`](cad/) | Parameters, editable CAD, release exports, and drawing sources |
| [`simulation/`](simulation/) | Benchmark and module cases, mesh and solver scripts, and convergence evidence |
| [`hardware/`](hardware/) | BOM, build documentation, electrical definition, and as-built records |
| [`experiments/`](experiments/) | Procedures, calibration, acquisition code and run logs |
| [`data/`](data/) | Raw observations, run metadata, and reproducible processed data |
| [`results/`](results/) | Verification records, technical report, shop manual, and methodology assessment |
| [`tests/`](tests/) | Automated engineering and pipeline checks |
| [`history/`](history/) | Superseded requirements and acceptance criteria |

Use the repository's `uv` environment for Python. Keep configurations, commands and evidence here, with enough revision and provenance information for a new session to resume without conversation history.
