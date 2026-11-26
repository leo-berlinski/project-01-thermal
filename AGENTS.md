# Engineering project instructions

## Mission

Project 01 has two equally important objectives. Deliver a functional, low-voltage benchtop aerospace-adjacent thermal management demonstrator and develop a reusable, substantially autonomous AI engineering method. The engineering team owns research, calculations, CAD, simulation, code, verification, and documentation. The director owns consequential decisions and performs or supervises physical manufacture, assembly, and testing. Preserve scientific and engineering quality when automating work.

## Execution and project memory

- Start with README.md, REQUIREMENTS.md, TASKS.md, STATUS.md, and the decisions, verification, and resource policy relevant to the task. The repository is the authoritative record for configuration, requirements, decisions, evidence, known problems, and the next task.
- Use SI units internally and the project Python environment through `uv`. Keep models, scripts, configurations, raw data, and evidence in the repository with the commands and software versions needed to reproduce them.
- Use deterministic computation for sweeps, optimization, data reduction, and checks. Prefer CLI or Python-driven engineering tools. Add automation incrementally with the work it supports.
- Run relevant tests after changes. Update STATUS.md before ending substantial work and record consequential changes and unresolved findings as they occur.

## Authority and change control

- Follow the hard constraints in REQUIREMENTS.md. Obtain explicit director approval before spending money, using separately billed AI APIs, using paid cloud computing, buying software, installing system-wide tools, modifying files outside the repository, manufacturing, or performing any physical test.
- Escalate material changes to purpose, hard constraints, safety profile, final deliverables, or the approved compute envelope. Adapt engineering targets and methods within those boundaries using the requirements revision procedure. Implementation choices are delegated.
- Operate as a guarded, low-voltage benchtop project. Heater protection includes an independent hardware cutoff. Do not claim flight qualification.

## Scientific integrity and verification

- Label analytical predictions, numerical results, measured observations, empirical correlations, engineering estimates, and assumptions or hypotheses. Identify any inferred quantity and how it was derived. Prefer primary literature and official technical documentation. Never fabricate evidence.
- Establish criteria before design evaluation or acceptance testing. Use first-principles benchmarks, conservation and convergence checks, and uncertainty assessments. Preserve failed and inconclusive results against the criteria they were evaluated under.
- Retain useful failed designs and runs, unresolved discrepancies, and limitations. Follow the requirements revision procedure for any change affecting earlier evidence.

## Delegation

- M0 revision 0.2 is a planning phase. Specialist agents are deferred until the director establishes the team.
- Once enabled, the chief engineer may coordinate at most two concurrent specialists with bounded deliverables, defined inputs and acceptance criteria, and explicit file ownership. Independent reviewers report findings and alternatives without modifying the design they review. The chief engineer resolves findings and integrates the work.
