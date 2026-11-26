# M3 workflow

Requirements 0.3 and the [M3 numerical criteria](M3_CRITERIA.md) govern this workflow. See the [model derivation and discretization](METHODS.md). Use the existing pinned uv-created M2 interpreter. See the [environment setup](../m2/README.md#install-the-isolated-m2-environment) for the lock. M3 adds no dependency or platform installation.

From the project root:

```sh
.venv-m2/bin/python -m simulation.m3 screen results/m3
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/selected_v1.json .m2-work/m3-replay/selected
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/reference_v1.json .m2-work/m3-replay/reference
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/variant_v1.json .m2-work/m3-replay/variant
.venv-m2/bin/python -m simulation.render_m3
```

Use a new output directory. To resume a failed stage with unchanged inputs and code, rerun with the same path and `--resume`. Completed stage hashes, input and dependency/code fingerprints are checked first. The controller preserves an unrecorded directory if interrupted between file move and state publication. In that narrow case use a new run directory. A preflight or physical-screen failure is explicit in evidence. Numerical `passed` means all production stages finished, and physical feasibility is carried by the individual screen flags.

The analysis model uses a Cartesian finite-volume mesh with eight axial cells, two base layers and four fin layers at level 1. Each dimension and each material interval doubles at levels 2 and 4. Stored `mesh_*.npz` archives hold SI edge arrays, a solid cell mask and the channel count. The schedule is generated from the same input geometry as build123d, including the modeled fin pitch and margins. The thermal mesh abstracts small supplier mounting holes and assumes nominal rectangular fin thickness. Air is one upwind bulk cell per passage per axial interval. The sparse direct solve has no iteration stopping parameter. This workflow writes STEP, vector drawings, temperatures, state, logs, scenario data and verifiable output hashes. It uses the M2 process controller for serialization, timeouts, memory and group termination. Case budget is 300 seconds total, up to 100 seconds per stage and one numeric thread. See the retained manifests for actual resource values. Gmsh and the M2 solver remain available for planar benchmarks.

Recoverability checks:

```sh
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/invalid_v1.json .m2-work/m3-replay/invalid
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/variant_v1.json .m2-work/m3-replay/restart --fixture-timeout
.venv-m2/bin/python -m simulation.m3 run simulation/m3/configs/variant_v1.json .m2-work/m3-replay/restart --resume
```

The first two commands intentionally return a status of 2. The fixture times out a parent and its heartbeat child after CAD. The normal resume verifies the CAD content and finishes the thermal stage. Compare engineering outputs using the manifest hashes. Runtime logs, timing and paths are host dependent.

Run the integrated recovery fixture after the production bundle exists:

```sh
.venv-m2/bin/python -m simulation.check_m3_recovery .m2-work/m3-recovery \
  --evidence results/m3/automation/recovery.json
```

It also refuses an altered CAD checkpoint, restores it, and compares regenerated engineering products with the published variant. OCCT may reorder assembly STEP presentation records between runs. The fixture checks the geometric exchange entities and CAD measurements, and requires byte-identical independent part STEP files, figures and numerical output.
