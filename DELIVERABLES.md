# Final package and completion checklist

**Revision 0.2 · 2026-11-26 · Approved baseline for M1.** The package must let the director build, assemble, commission and test the documented hardware, and let another engineer or AI session reproduce the calculations and carry the project forward. The [roadmap](TASKS.md) defines gate criteria. These checks specify the scope of the release.

| Package | Contents and acceptance check | Due |
| --- | --- | --- |
| Scientific basis | Verified literature references, governing physics, derivations, model assumptions with validity limits, calculations and sensitivity studies. Link each important correlation and input to its source and state limitations. | M1/M7 |
| Computational package | Source and pinned environments, tests and commands, parameter sets, CAD and mesh generators, simulation configurations, numerical outputs, conservation and convergence evidence, optimization methodology and results, plots, manifests and reports. Reproduce representative cases and verify the CLI failure paths. | M1–M4/M7 |
| Mechanical release | Editable parametric source, complete component and assembly models, component and assembly STEP, manufacturing PDF drawings and editable or regenerable drawing data. Check units, revision, materials and tolerances, and verify CAD-to-simulation-to-prototype mapping. | M4/M5 |
| Electrical and acquisition | Wiring/schematic, selected component ratings and calculations, acquisition setup and software, as-built configuration, independent heater protection, commissioning and troubleshooting instructions, and firmware and programming instructions if applicable. Verify the protection and measured data path at commissioning. | M4/M5 |
| Procurement and manufacture | Costed BOM with vendor/part references, stock, tools and equipment, approvals, detailed manufacturing and assembly sequence, inspection dimensions and checks, and final spend ledger. Verify the release forecast and final incremental spend independently against the cap. | M4/M7 |
| Experimental evidence | Calibration and instrument setup, approved procedure and safety controls, raw and processed data, acquisition and reduction code where used, as-built configuration, model comparisons, uncertainty, limitations and discrepancy records. Reproduce the processed tables and figures from raw inputs. | M5–M7 |
| Final technical report | Self-contained account for an aerospace engineering undergraduate. Include theory, alternatives, key decisions, design evolution, tradeoffs, failed approaches, numerical verification, bench results, uncertainty, limitations and conclusions. Link claims to evidence and reproduction commands for independent review. | M7 |
| Manufacturing and operating manual | A separate concise shop/bench document. Include required tooling, parts and stock, setup, fabrication and assembly steps, inspection, wiring, commissioning, approved operation and shutdown, and troubleshooting. A reader should be able to follow it using the released drawings and BOM without recreating the design. | M4 draft / M7 as-built |
| AI engineering methodology | Document roles, task boundaries and delegation, persistent records and handoff, tool interfaces, pipeline and verification, requirement changes, human interventions, observable resource use, lessons, and recommendations for larger projects. Demonstrate clean-checkout reproduction and a parameter-driven iteration without manual CAD re-entry, then assess where human work remains and why. | M7 |

## Mechanical release checklist

- Provide part and assembly identifiers, revision, units, scales, projection, and feature datums. Include orthographic views and sections or details needed to fabricate and inspect the part.
- Show dimensions and tolerances needed for stock, interfaces, fits, fastening, and thermal contact. State material specifications, relevant surface finishes, and assembly callouts. Tie purchased parts and interfaces to the BOM.
- Inspect PDF exports for scale, legibility and completeness. Cross-check release drawings against the geometry, BOM and inspection plan. Check representative dimensions and assemblies after STEP round-trip. Keep editable CAD or regenerable parametric source and preserve drawing annotations as source.
- Establish revision mapping among parameters, CAD, drawing, mesh and simulation case, and as-built prototype. Document any manual release operation.

## Custom PCB checklist, if justified

Provide schematics, calculations and component rationale, editable layout, ERC/DRC reports, Gerbers and drill outputs, BOM and placement data, firmware and acquisition software as applicable, and programming, assembly, commissioning and troubleshooting instructions. Link fabrication and as-built revisions to the system. Independent hardware heater protection remains required.

## Project closeout

Check every requirement and hard constraint against a result or explicitly authorized project disposition. A completed demonstrator requires safe, functional thermal acceptance under the current baseline. The report must preserve earlier failures and distinguish validated outcomes, remaining model discrepancies, and untested claims. Demonstrating the methodology also requires the reproducible pipeline and documented handoff.

## M4 release artifact index

The [M4 package](results/m4/README.md) indexes the edition of each artifact, editable sources, STEP, vector mechanical and electrical drawings, the report and separate illustrated build manual. The [M4B/M4C checklist](hardware/m4/RELEASE.md) distinguishes procurement, incoming fit and exact fabrication authorization. Physical authorization and evidence remain recorded separately from CAD, drawing and synthetic verification.
