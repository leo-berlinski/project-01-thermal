"""Reproduce M3 screening and supervised CAD/thermal cases."""
import argparse
import json
import os
from pathlib import Path
import signal
import sys

from simulation.m2.__main__ import (
    GIB, ROOT, allocated_bytes, compute_lock, footprint, run_path, runtime_env, signature, supervise,
)
from simulation.m2.common import digest, require, write_json

SOURCE = Path(__file__).resolve().parent


def hashes(directory):
    return {str(file.relative_to(directory)): digest(file)
            for file in sorted(directory.rglob("*"))
            if file.is_file() and file.name != "stage.log"}


def design_signature(config, design):
    from .design import CONFIGS
    references = [*SOURCE.glob("*.py"), *CONFIGS.glob("*.json"), SOURCE / "M3_CRITERIA.md",
                  ROOT / "analysis/model.py", ROOT / "analysis/config.py", ROOT / "analysis/configs/m1_v1.json",
                  design.fan_path, ROOT / "simulation/m2/__main__.py", ROOT / "simulation/m2/cad.py"]
    environment = signature()
    return {"design_id": design.design_id, "requirements_revision": "0.3", "configuration_sha256": digest(config),
            "python": environment["python"], "tools": environment["tools"], "platform": environment["platform"],
            "source_sha256": {str(file.relative_to(ROOT)): digest(file) for file in sorted(set(references))}}


def verify_disk(output):
    free, size = footprint(output)
    generated = sum(allocated_bytes(ROOT / "results" / folder) for folder in ("m1", "m2", "m3"))
    generated += allocated_bytes(ROOT / ".m2-work")
    require(generated < 2 * GIB and free >= 20 * GIB and size <= GIB // 2, "M3 resource envelope exceeded")


def run(config, output, resume, fixture):
    from .design import read_design
    output = run_path(output)
    state_file = output / "run_state.json"
    if resume:
        state = json.loads(state_file.read_text())
    else:
        output.mkdir(parents=True)
        state = {"status": "validating", "attempts": [], "completed": {}}
    try:
        design = read_design(config)
    except (TypeError, ValueError, OSError) as error:
        if not resume:
            state.update(status="invalid_input", error=str(error), input_path=str(config))
            write_json(state_file, state)
        raise
    contract = design_signature(config, design)
    if resume:
        require(contract == state["contract"], "M3 resume refused changed input, dependencies or source")
        require(digest(output / "input.json") == contract["configuration_sha256"], "M3 saved input changed")
        for stage, checksum in state["completed"].items():
            require(hashes(output / stage) == checksum, f"M3 complete {stage} checkpoint changed")
    else:
        (output / "input.json").write_bytes(config.read_bytes())
        state["contract"] = contract
    for stage in ("cad", "analysis"):
        if stage in state["completed"]:
            continue
        # Preserve any products moved before an interrupted state publication.
        target = output / stage
        require(not target.exists(), f"Unrecorded stage output at {target}. Start a new run to preserve it.")
        verify_disk(output)
        action = "fixture" if fixture and stage == "analysis" else stage
        args = [sys.executable, "-m", "simulation.m3", "_stage", action, str(output / "input.json")]
        directory = output / "attempts" / f"{len(state['attempts']) + 1:02d}-{action}"
        index = 1
        while directory.exists():
            directory = directory.with_name(f"{directory.name}-{index}")
            index += 1
        directory.mkdir(parents=True)
        products = directory / "products"
        products.mkdir()
        log_path = directory / "stage.log"
        wall_remaining = 300 - sum(attempt["wall_seconds"] for attempt in state["attempts"])
        require(wall_remaining > 0, "M3 case campaign time exhausted")
        timeout = min(1.5 if action == "fixture" else 100, wall_remaining)
        record = supervise([*args, str(products)], log_path, output, timeout, runtime_env())
        record.update(stage=stage, action=action, timeout_seconds=timeout,
                      log=str(log_path.relative_to(output)), log_sha256=digest(log_path))
        state["attempts"].append(record)
        state["status"] = record["reason"]
        write_json(state_file, state)
        if record["reason"] != "completed":
            raise ValueError(f"M3 {stage} {record['reason']}. See {log_path}.")
        verify_disk(output)
        state["completed"][stage] = hashes(products)
        products.replace(target)
        write_json(state_file, state)
    state["status"] = "passed"
    write_json(state_file, state)
    write_json(output / "manifest.json", contract | {"status": "passed", "files": state["completed"],
                                                   "attempts": state["attempts"]})


def stage(name, config, output):
    from .design import read_design
    if name == "fixture":
        from simulation.m2.__main__ import execute_stage
        execute_stage("timeout_fixture", config, output)
        return
    design = read_design(config)
    if name == "cad":
        from .cad import build, export_checked
        from .figures import drawings, plot_assemblies
        parts = build(design)
        record = export_checked(parts, output)
        drawings(design, parts, record, output)
        plot_assemblies(parts, output)
    else:
        from .analysis_run import cases
        cases(design, output)


def main():
    os.environ.update(runtime_env())
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    trade = sub.add_parser("screen")
    trade.add_argument("output", type=Path)
    case = sub.add_parser("run")
    case.add_argument("config", type=Path)
    case.add_argument("output", type=Path)
    mode = case.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--fixture-timeout", action="store_true")
    worker = sub.add_parser("_stage")
    worker.add_argument("stage", choices=("cad", "analysis", "fixture"))
    worker.add_argument("config", type=Path)
    worker.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "_stage":
            stage(args.stage, args.config, args.output)
        else:
            signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
            with compute_lock():
                if args.command == "screen":
                    output = run_path(args.output)
                    output.mkdir(parents=True, exist_ok=True)
                    verify_disk(output)
                    from .design import screen
                    from .figures import trade_figure
                    trade_figure(screen(output), output)
                else:
                    run(args.config.resolve(), args.output, args.resume, args.fixture_timeout)
    except (ValueError, TypeError, OSError, RuntimeError, KeyError) as error:
        print(json.dumps({"status": "error", "message": str(error)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
