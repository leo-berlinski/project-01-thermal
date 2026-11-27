# Local computational resource policy

**Revision 0.2 · 2026-11-26 · Approved initial limits.** Use local compute and the existing Codex subscription. Storage is the tightest observed resource.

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
| Specialist agents | At most two active specialists across Project 01 plus the chief engineer. Share the same compute limits across agents. See [AGENT_WORKFLOW.md](AGENT_WORKFLOW.md). |

## Implementation and exceptions

- Use analytical screening and sensitivity studies first. Run coarse meshes on shortlisted cases and refine only for design quantities and uncertainty. A limit reached before mesh or model verification makes the result unresolved. Reduce model complexity where defensible or escalate the resource need.
- Before launch estimate cell count, storage and memory, assign an output directory and run ID, and set bounded concurrency and timeouts. For a sweep or refinement campaign, fix the case list and total wall-clock budget using pilot timings. Count retries against that budget. Log commands, environment, start/end times, peak memory and stored bytes where observable, cell counts, exit reason, and warnings. Later automation must supervise and terminate host or guest subprocesses it starts so a timed-out job cannot continue unnoticed.
- Write stage-completion records and solver restart states at verified intervals. Start with checkpoints around every 10–15 minutes for restartable runs within the storage allowance. Keep the most recent valid restart state and the evidence needed to reproduce significant results. On interruption, resume only after checking input hashes, solver version, output integrity, and remaining budget. Keep failures and logs linked to the run ID. Compact redundant intermediate fields and retain raw bench data, release results, and verification evidence.
- Tune settings within the envelope as measured data justify. Document changes. Seek director approval before paid resources, separately billed APIs, system-wide installation, changes outside the repository, or a material increase in compute limits. Treat exceeding the listed ceilings as outside the initial authorization unless the director revises the envelope.

## M2 operating record

The native check ran on an 8-core Apple M3 with 16 GiB RAM. The M2 isolated environment and wheel cache occupied about 1.4 GiB in aggregate. Host available space observed after installation was about 27 GiB. The [production manifests](results/m2/README.md) record stage time, observed group RSS and bytes, with less than 0.5 GiB sampled peak RSS and less than 15,000 cells per run. No change to the approved envelope was required.

M2 enforces repository-local campaign serialization and one numerical thread per stage. Its stage and campaign deadlines are 60 and 300 s, with time billed across recorded attempts. It samples group RSS, checks run storage and the 20 GiB reserve, and counts cumulative output under the documented `.m2-work` and `results/m2` roots. The host sandbox confines system-wide enumeration. macOS `libproc` supports group-targeted sampling and the timeout fixture verifies descendants stop. Stage checkpoints suffice at the measured runtimes. Interrupted runs are revalidated by source, input and stage-output hashes before reuse.

The approval-only general CFD proposal has 2 vCPUs, 4 GiB guest RAM and an initial 5 GiB virtual disk, subject to the 6 GiB aggregate extra environment/VM growth and 20 GiB host-reserve gates. Actual host allocation and apt simulation decide whether provisioning can proceed at each step. See the [proposal and exact commands](reviews/m2_research.md#candidate-approval-scope-and-commands).

## M3 operating record

M3 uses the pinned native M2 environment and shared job lock. The selected fine mesh has 120,704 solid and channel control volumes. Run supervisors use one numerical thread, up to 100 s per stage and 300 s per case including attempts, plus the existing memory and disk checks. The [M3 manifests](results/m3/README.md) inventory actual time, peak sampled process-tree RSS, storage, disposition and tool versions. No compute envelope expansion or additional application installation was needed.

## M4A scoped disk exception

On 2026-11-26 the director explicitly authorized a temporary minimum of 16 GiB free for M4A CAD, PDFs and tests. The exception applies only to those jobs. Existing CPU, concurrency, runtime, memory, storage-growth and authorization limits govern. M2/M3 production guards retain their 20 GiB minimum. The standard minimum resumes after M4A.

During M4A the volume fell to 14.45 GiB free. Final CAD/PDF generation paused until the director restored free space to approximately 17.41 GiB. The 16 GiB temporary floor stayed in effect throughout the resumed runs.

The M4A work used the temporary reserve only. Restore the standard 20 GiB floor for additional campaigns unless the director approves a new exception.
