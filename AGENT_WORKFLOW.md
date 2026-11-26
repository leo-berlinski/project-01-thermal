# Project 01 agent workflow

## Roles

| Role | Responsibility |
| --- | --- |
| Chief engineer | Runs the primary Codex chat. Owns system integration, implementation, CAD, CFD, software, requirements, technical decisions, and final deliverables. Assigns work, assesses evidence, and integrates accepted findings. |
| `researcher` | Finds and assesses primary literature, authoritative documentation, correlations, and benchmarks. Derives results, compares alternatives and feasibility, and states what sources were accessed and what assumptions the conclusions require. |
| `verifier` | Attempts to falsify the result under the frozen criteria. Reproduces important checks when practical and reports defects, evidence gaps, and proposed corrections. |
| Director | Sets project intent, approves consequential changes and actions reserved under the hard constraints, and performs or supervises manufacture, assembly, and testing. Can redirect or stop delegated work. |

## Discovery and delegation

Open the repository as a local project and start a fresh Codex chat rooted there. Codex loads project configuration for trusted projects. It discovers standalone role files in [`.codex/agents/`](.codex/agents) and uses each file's `name` for role selection. Ask the chief engineer to spawn the role by that name using native subagents. Use the current workspace permissions and the existing Codex subscription. [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents) · [Configuration basics](https://learn.chatgpt.com/docs/config-file/config-basic#configuration-precedence)

The chief engineer can delegate during engineering tasks when the assignment benefits from independent judgment, specialist knowledge, or parallel work. Use independent review for consequential checks such as analytical or numerical benchmark acceptance, build release, and closeout. Handle routine changes directly.

For an assignment, give the objective and completion criteria, the relevant file paths and input revision or exact working-tree state, the expected output, the constraints and resource budget, and any exclusive output path. Supply the verifier with the frozen criteria and the artifacts under review. For independent reproduction, provide the inputs and criteria first and compare with the implementation or expected result afterward where practical.

## Evidence, ownership, and decisions

- Start from [AGENTS.md](AGENTS.md), [README.md](README.md), [STATUS.md](STATUS.md), [TASKS.md](TASKS.md), and the governing [requirements](REQUIREMENTS.md), [verification plan](VERIFICATION.md), [decisions](DECISIONS.md), and [resource policy](COMPUTE_POLICY.md). Use versioned inputs and recorded commands. Treat the repository as the durable record across chats.
- Specialists ordinarily report findings in the parent chat. Assign a separate repository path to each specialist when an artifact is needed. Keep review inputs stable while a check is active and give the revised inputs to the verifier if they change. The chief engineer controls edits to shared design and project records. The verifier preserves the reviewed files and acceptance criteria.
- Evaluate findings against the stated sources, assumptions, and baseline. Resolve disagreements with the relevant derivation, source, or deterministic check. Record significant dispositions and their rationale in [DECISIONS.md](DECISIONS.md), link supporting evidence, and put unresolved findings and the next action in [STATUS.md](STATUS.md).
- Specialists can propose revisions. The chief engineer applies the [requirements revision procedure](REQUIREMENTS.md#requirements-revision-procedure) for adaptable targets, including impact assessment, archiving earlier criteria, and freezing new criteria before evaluation. Preserve earlier results against their original criteria. Refer changes covered by hard constraints to the director.

## Resources and intervention

[Project configuration](.codex/config.toml) caps open specialist threads at two per session, excluding the chief engineer. The chief engineer schedules work across project chats within the project-wide limit of two active specialists and closes completed subagent threads when needed to free slots. Specialists work directly for the chief engineer and may not delegate. `max_depth = 1` enforces one child level on Codex's V1 backend. V2 ignores that setting, so it relies on the role and project instructions for direct delegation. The role files omit model and reasoning overrides. With no spawn overrides or other configured subagent defaults, specialists inherit both from the chief engineer. [Bundled Codex configuration schema](https://raw.githubusercontent.com/openai/codex/rust-v0.169.0-alpha.11.1/codex-rs/core/config.schema.json) · [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)

All agents share the [engineering compute envelope](COMPUTE_POLICY.md). Use short, bounded assignments, avoid overlapping resource-intensive jobs, and count specialist compute against the same host limits. Obtain the director's approval for resource exceptions and other reserved actions under [REQUIREMENTS.md](REQUIREMENTS.md#hard-constraints). Specialists inherit the parent's sandbox and approval settings. Their file ownership rules govern conduct within those permissions.

The director can inspect subagent activity from the main chat or open the subagent thread in the desktop background-agent panel where available. Ask the chief engineer to redirect, interrupt, or close a particular agent by name. In the interactive CLI, `/subagents` can switch between threads. Answer approval requests through the client and record consequential approvals in the project decision log. [Codex thread controls and approvals](https://learn.chatgpt.com/docs/agent-configuration/subagents#orchestration-and-thread-controls)

## Resuming work

Record completed checks, unfinished work, input revision, output paths, unresolved findings, and the next action in the project records before a planned pause. On resumption, read [STATUS.md](STATUS.md) and inspect the current file state, evidence, and any running or interrupted jobs. Continue an existing specialist thread if available. Otherwise reissue the unfinished portion with the recorded inputs, accepted evidence, and remaining budget. Check engineering restart states against the [resource policy](COMPUTE_POLICY.md) before rerunning a job.

## Configuration check and live smoke test

The installed ChatGPT desktop build is `26.1111.21308` (build `27194`) with bundled `codex-cli 0.169.0-alpha.11.1`. Python's `tomllib` parsed all three files and checked the role fields, names, and thread settings. The bundled executable passed `codex app-server --strict-config --print-startup-config` in the trusted repository and accepted both settings as explicit values. It rejected a zero thread limit. The saved CLI configuration has no subagent model or reasoning defaults. The setup chat exposed a generic spawn interface, and the sandbox blocked a separate app-server configuration query. Named-role spawning and desktop controls await a live check.

In a fresh local Codex chat rooted at this trusted repository, submit the following prompt for a live smoke test. To test the bundled CLI, start an interactive session with `codex -C .` from the repository root and use the same prompt.

> Run a read-only Project 01 subagent smoke test. Spawn exactly one custom `researcher` to identify the two project objectives and cite where it read them in `README.md`. Spawn exactly one custom `verifier` to independently check the delegation and approval boundaries in `AGENTS.md` against HC-02 and HC-03 in `REQUIREMENTS.md` and report any inconsistency. Wait for both results and report the actual native role names and outcomes. Make no file edits and start no engineering work.

Pass when the activity or native spawn results identify both configured roles, both return their bounded findings, and the worktree diff is unchanged. If the client lacks a named-role selector or rejects either role, report the smoke test as incomplete and record the client and build. Try the bundled CLI from the same trusted repository when the desktop surface lacks named-role selection.
