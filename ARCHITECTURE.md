# System and workflow architecture

**Revision 0.4 · 2026-11-26 · Active architecture.**

The director accepted the physical concept from revision 0.1. A single resistive heater surrogate conducts heat through a replaceable interface into a finned exchanger. One low-voltage air mover drives room air through a guarded duct. A removable exchanger supports later geometry studies while keeping the first build simple.

```mermaid
flowchart LR
    Supply[Current-limited DC supply] --> Protection[Manual disconnect and hardware cutoff]
    Protection --> Heater[Resistive heater surrogate]
    Supply --> Fan[Air mover and drive]
    Heater -->|Conduction through interface| Fins[Heat exchanger]
    Intake[Room air] --> Fan --> Passage[Duct test section] --> Exhaust[Exhaust to room]
    Fins -->|Convection| Passage
    Heater -. Source temperature and heater power .-> DAQ[Instrument readings and run records]
    Passage -. Inlet temperature .-> DAQ
    Fan -. Fan setting and power .-> DAQ
```

## Physical interfaces and models

| Interface | Controls and evidence |
| --- | --- |
| Heater to exchanger | Specify attachment and preload, thermal interface, source temperature datum, and paths for heat leakage. Use a reproducible mounting and measurement procedure. |
| Exchanger to duct | Document inlet and outlet planes, air path, seals, mount datums, and geometry used in the models. Add pressure taps or a removable measurement fixture only if justified by the instrumentation plan. |
| Air mover to duct | Seek an appropriate fan pressure–flow curve and estimate the installed operating range from system-loss predictions. Independently measure airflow only where equipment and the fixture uncertainty support it. Free-air flow is a boundary of the fan curve, not the installed flow. |
| Supply and protection | Route heater and fan power so they can be assessed separately. Specify a current-limited bench supply, overcurrent protection, manual disconnect, guards, and an independent hardware cutoff. |
| Bench data | Use existing instruments where access, range, and uncertainty are established. Paired manual readings with timestamps or an existing CSV export are viable for steady state. Consider modular sensors and USB serial if they simplify repeatable acquisition. Automation covers reduction from the stored readings. |
| CAD to simulation and manufacture | A versioned SI parameter set defines the component solids, assembly placement, and supported drawings. Convert units explicitly at export. Maintain stable interface names or geometry-based patch rules and record correspondence among CAD, mesh, simulation, and as-built revisions. |

Start with resistance networks, pressure-loss correlations, and fan/system-curve estimates. Carry uncertainty in contact resistance, leakage, material properties, and airflow when screening. Apply verified three-dimensional solid conduction coupled to channel energy transport to the baseline and shortlisted geometry. Estimate installed flow separately using the branch pressure model. Represent the actual test-datum locations and account for parasitic heat paths. Record flow regime and model choice. An independently bounded airflow can support a conditional thermal comparison, with the flow uncertainty propagated. Validation without direct flow and pressure measurements cannot establish air-side model accuracy.

The single-source surrogate represents a benchtop heat load. Altitude, vibration, EMI, junction-temperature qualification, and aircraft integration are beyond the stated test conditions.

## Incremental computational workflow

Use the locked Python environment for analytical models, orchestration, tests, and reports. The qualified generic path uses build123d, Gmsh and a native planar solver. M3 uses the qualified native dependencies for the actual-module CAD and reduced numerical models. See [ENVIRONMENT.md](ENVIRONMENT.md) for the tool evaluation and adoption tests.

1. Read a versioned parameter set and requirements revision. Check units, the schema, and input constraints before generating artifacts.
2. Generate component and assembly geometry. Check solid validity, envelope, interfaces, and intended clearances. Export STEP and simulation inputs with geometry and patch identifiers. For supported release configurations generate drawing views and annotations from the same definitions.
3. Run analytical screening. Generate a mesh and solve shortlisted numerical cases after geometry, mesh, and resource preflight checks. Use conventional deterministic searches for optimization.
4. Extract engineering metrics, conservation and convergence status, and resource use. Evaluate limits and generate tables, plots, and a reproducible report from structured outputs. Retain warnings, failed and skipped stage states, and the relevant logs.
5. Store run manifests with the parameter and requirement revisions, geometry and mesh IDs, source version and input hashes, tool versions, commands, conditions, checks, output paths, and disposition. Reuse results only with compatible inputs and tool versions. Keep bench data and reduction commands linked to the as-built configuration.

Implement the stages as small Python entry points and versioned tool scripts. Coordinate them through a few CLI commands. Keep the deterministic steps runnable without an AI session and avoid a workflow service unless a demonstrated need arises. The [roadmap](TASKS.md) stages this work alongside engineering and the [resource policy](COMPUTE_POLICY.md) bounds each run.

Validate the requested stage inputs before loading its optional backend. CAD kernels, mesh generators, and CFD solvers can write startup, license, warning, or progress messages even when an operation fails. Python stream redirection does not capture native file-descriptor writes, MPI ranks, or guest processes. Capture tool stdout and stderr in run-scoped logs, including for native CAD work executed in a worker process. The top-level CLI should emit the structured failure with the stage, message, and applicable log references after recording the tool exit or timeout.

### M2 staged qualification

The [native M2 CLI](simulation/m2/README.md) passes one versioned SI input through CAD/STEP and vector drawings, conformal named MSH regions, a direct planar solver, and figures and metrics. CAD and Gmsh use separate subprocesses. Each step publishes durable hashes and a manifest links the recovered stages. The qualified mesh interface carries a planar solid–fluid contact through parameter variation and STEP reimport. The [M2 evidence](results/m2/README.md) supports this generic workflow. The M3 design model has a separate verification contract and does not extend the planar momentum solver.

## M1 reference configuration

The [M1 model and results](results/README.md) use a centered source and shrouded plate-fin core with parallel tip and side clearance paths and a manufacturer-derived blower curve. The default analytical heat sink is 55 × 65 mm with an 18-fin, 27 mm-high array and a 5 mm base. A lighter, lower-slot-ratio geometry and a lower-power blower are comparison cases. The fit envelope leaves a short nominal plenum allowance and installed flow distribution remains unresolved. Keep the interface and airflow estimates traceable when mapping the analysis configuration to the M3 CAD and numerical geometry.

## Initial physical budget allocation

These are planning allowances in USD. Replace them with an inventory and costed BOM before release.

| Category | Allowance |
| --- | ---: |
| Heater, wiring, and protection | $25 |
| Heat exchanger stock, interface material, and fasteners | $30 |
| Air mover, duct, and guards | $20 |
| Essential sensing, measurement and acquisition supplies | $30 |
| Shipping, tax, and contingency | $40 |
| **Total planning allocation** | **$145** |

Machining access was reported. Machine availability, meter ranges, temperature reference, bench supply, stock, and charges remain unconfirmed. Plan the minimum bench program around credible temperature and electrical measurements. Specialized flow or pressure equipment may be omitted if its value or access does not justify the cost.

## Electronics decision

Compare modular instruments and off-the-shelf sensor or controller boards with a custom acquisition, sensor, control, or power PCB at M4. Assess functionality, total cost, integration and troubleshooting effort, reliability, and educational value. Prefer modular hardware unless a custom design solves a defined problem within the approved budget and schedule. Any custom board requires the [electronic release package](DELIVERABLES.md) and manufacturing authorization. Maintain independent hardware heater protection in either case.

## Selected M3 module

The [M3 design](results/m3/README.md) uses a stock 60 mm skived sink and an independently powered 60 mm axial fan, with a 22 mm transition, nominal 0.60 mm tip gap, side seals, perforated guards, a centered underside resistor, spring clamps and a terminal shield. The [M4 handoff](hardware/M3_design_notes.md) defines the usable CAD datums, guarded hardware cutoff and deliberate-reset architecture, separate DC branches, budget and validation measurements. The open installed air distribution and case/joint characteristics determine the quantitative bounds for bench validation.

## M4A through M6 interfaces

M4A qualifies digital geometry, drawings, electrical logic and synthetic reduction. M4B gates checkout and site access. M4C disposes of incoming geometry before a drawing is authorized for fabrication. M5 is the first stage for physical commissioning and protective tests under director-approved procedures. M6 retains independent cold starts and held-out thermal validation. Refer to the [M4 release checklist](hardware/m4/RELEASE.md).

Rev A clamps the stock base and transverse HS50 heater to a 6 mm spreader. The fixed module nominal envelope is measured without the detachable test support. The heater and fan/control use separate isolated current-limited DC domains. Two NC thermostats remove both hardwired latch feeds and separate series relays interrupt heater power. Acquisition is independent of protection. See the [electrical definition](hardware/m4/ELECTRICAL.md) and [test sequence](hardware/m4/COMMISSIONING.md).
