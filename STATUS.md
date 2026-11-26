# Project status

**2026-11-26 · M0 revision 0.2 ready for director review.** The director accepted the physical concept. Acceptance of the revised planning baseline and organization of specialists are pending.

## Completed

- Revised the dual objectives, authority, system and engineering requirements, experimental scope, deliverable checks, and roadmap. Preserved the [0.1 requirements and verification plan](history/M0-0.1.md) and documented changes and impacts in the [decision log](DECISIONS.md).
- Reviewed programmatic CAD, drawing and CFD options against upstream sources. build123d with generated vector drawings and an OpenFOAM ARM64 guest are the provisional first choices. Local adoption has yet to be demonstrated.
- Inventoried the host and established a proposed [resource policy](COMPUTE_POLICY.md). The existing locked Python environment is the basis for M1.
- Checked local document links, all 16 current and 15 archived requirement-to-evidence mappings, the eight gates, and the $145 allocation. The offline lock, package consistency, and numerical and plotting smoke checks passed. Pytest collected zero engineering tests.

## Configuration and evidence

The reference concept is a single heater, removable finned exchanger, one low-voltage air mover and a guarded duct. Targets are 20 W nominal and 10 W nominal thermal characterization points, one fan setting and three runs. There is no completed module CAD, mesh, simulation, or bench result. Detailed design, M1, tool installation, procurement and physical testing are deferred. No specialists have been started.

## Risks and dependencies

| Item | Resolution point |
| --- | --- |
| Essential metrology and parts | Confirm availability, usable ranges and uncertainty for the bench supply, temperature probes/reference, and electrical meters. Validate the $145 allocation with a costed BOM and confirmed stock and shop charges at M4. |
| Airflow and model agreement | Obtain an applicable fan curve or other independent bound on installed airflow before freezing the thermal comparison. Unbounded airflow can make model agreement inconclusive. Direct flow and pressure measurements remain secondary. |
| CAD, drawings and meshing | Confirm native ARM64 dependency resolution and the unattended two-variant STEP/PDF/mesh handoff at M2. Shop suitability, Fusion CAM and any bounded GUI release operations remain to be checked. |
| Compute and installation | Recheck disk headroom before provisioning. A default pilot preserves 20 GiB free on the host. Check guest installation, resource use and cancellation before running a module case. |
| Physical safety | Set the commissioning method and temperature limits through a hazard review. Verify independent power interruption, protection and guards under an authorized procedure. |

## Next actionable task

Review and accept revision 0.2, including the minimum bench scope, tool qualification plan, resource envelope, and deliverables. Establish the specialist organization after that review. The first M1 work package is a versioned CLI for the analytical slab and laminar channel benchmarks with automated checks. Confirm core bench and shop equipment access in parallel as information becomes available.
