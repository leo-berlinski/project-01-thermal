# Local computational resource policy

**Revision 0.2 · 2026-11-26 · Proposed initial limits.** Use local compute and the existing Codex subscription. Storage is the tightest observed resource.

| Host capacity | Observed on 2026-11-26 |
| --- | --- |
| CPU | Apple M3, ARM64, 8 cores (4 performance and 4 efficiency) |
| Memory | 16 GB reported by macOS |
| Repository volume | 29,710,980 KiB available, about 28.3 GiB. `df -kP .` reported 94% capacity used. |
| Workspace | About 178 MiB including about 177 MiB for the existing Python environment |

Use `/usr/sbin/system_profiler SPHardwareDataType` for CPU and memory and `df -kP .` for available storage. Recheck storage before any installation, meshing campaign, or CFD job. The inventory is a snapshot.

## Initial envelope

| Resource | Initial limit |
| --- | --- |
| Concurrent computation | One resource-intensive CAD, meshing, solver, or sweep job at a time, including jobs inside a guest. Routine read-only checks may run alongside it. |
| CPU | Up to two CPU-bound workers in aggregate for engineering compute. Limit guest allocation to two vCPUs and cap numerical library threads and MPI ranks so they do not multiply. Two workers are a scheduling limit, not a guarantee about macOS utilization or core affinity. |
| Memory | Up to 4 GiB aggregate process-tree resident memory for native engineering jobs. If running in a guest, allocate at most 5 GiB guest RAM and budget at most 4 GiB for the guest job. Measure native or guest use at the appropriate boundary. Pause or stop when memory pressure makes the host unresponsive or limits are approached. |
| Runtime | Up to 20 minutes per initial screening CFD run and 60 minutes per verification or shortlisted solver invocation. Apply an explicit timeout to meshing and other heavy stages, initially no more than 20 minutes each. |
| Mesh size | Start around 50,000–150,000 total cells for screening, fewer for simple benchmarks. Initial ceiling of 500,000 total cells across solid and fluid regions per case. Base refinement on verification needs and measured resource use. |
| Data and storage | Up to 512 MiB of generated output per job and 2 GiB cumulative generated data across host and guest. Limit growth from environments and VM files, excluding generated data already counted, to 6 GiB. Keep at least 20 GiB free on the host volume. Check actual allocations and forecast growth before provisioning. |
| Specialist agents | Zero during M0 revision. Once the director establishes the organization, at most two active specialists plus the chief engineer. Share the same compute limits across agents. |

## Implementation and exceptions

- Use analytical screening and sensitivity studies first. Run coarse meshes on shortlisted cases and refine only for design quantities and uncertainty. A limit reached before mesh or model verification makes the result unresolved. Reduce model complexity where defensible or escalate the resource need.
- Before launch estimate cell count, storage and memory, assign an output directory and run ID, and set bounded concurrency and timeouts. For a sweep or refinement campaign, fix the case list and total wall-clock budget using pilot timings. Count retries against that budget. Log commands, environment, start/end times, peak memory and stored bytes where observable, cell counts, exit reason, and warnings. Later automation must supervise and terminate host or guest subprocesses it starts so a timed-out job cannot continue unnoticed.
- Write stage-completion records and solver restart states at verified intervals. Start with checkpoints around every 10–15 minutes for restartable runs within the storage allowance. Keep the most recent valid restart state and the evidence needed to reproduce significant results. On interruption, resume only after checking input hashes, solver version, output integrity, and remaining budget. Keep failures and logs linked to the run ID. Compact redundant intermediate fields and retain raw bench data, release results, and verification evidence.
- Tune settings within the envelope as measured data justify. Document changes. Seek director approval before paid resources, separately billed APIs, system-wide installation, changes outside the repository, or a material increase in compute limits. Treat exceeding the listed ceilings as outside the initial authorization unless the director revises the envelope.
