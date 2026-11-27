"""Bounded digital release generator using the existing engineering supervisor."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess
from time import monotonic, sleep, time

import psutil

from simulation.m2.__main__ import (
    GIB, ROOT, allocated_bytes, compute_lock, group_members, run_path, runtime_env, signature,
    terminate_group,
)
from simulation.m2.common import digest, require, write_json

SOURCE = Path(__file__).resolve().parent


def stage(config, output, action):
    from .check import package
    from .model import make_parts

    data = json.loads(config.read_text())
    revision, parts, installed, fixture = make_parts(data)
    record = package(parts, installed, fixture, output)
    if action == "full":
        from .drawing import render
        render(revision, parts, installed, fixture, record, output)
    print(f"Passed {action} for Rev {revision}: {record['envelope_mm']} mm, {len(parts)} part sets.")


def supervise_m4(command, log, output, environment):
    start = monotonic()
    started = time()
    reason = "failed"
    peak_rss = 0
    with log.open("w") as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream,
                                   stderr=subprocess.STDOUT, env=environment, start_new_session=True)
        try:
            while True:
                rss = 0
                for member in group_members(process.pid):
                    try:
                        rss += member.memory_info().rss
                    except psutil.Error:
                        continue
                peak_rss = max(rss, peak_rss)
                if peak_rss > 4*GIB:
                    reason = "memory_limit"
                    break
                if shutil.disk_usage(ROOT).free < 16*GIB or allocated_bytes(output) > GIB//2:
                    reason = "disk_limit"
                    break
                if monotonic() - start >= 115:
                    reason = "timeout"
                    break
                code = process.poll()
                if code is not None:
                    reason = "completed" if code == 0 else "failed"
                    if list(group_members(process.pid)):
                        reason = "surviving_children"
                    break
                sleep(.08)
        except KeyboardInterrupt:
            reason = "cancelled"
        finally:
            terminate_group(process)
            code = process.wait()
    return {"command": command, "started_unix_time": started, "wall_seconds": monotonic()-start,
            "peak_sampled_aggregate_rss_bytes": peak_rss, "exit_code": code, "reason": reason,
            "all_group_members_stopped": not list(group_members(process.pid))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=SOURCE / "design.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--geometry-only", action="store_true")
    parser.add_argument("--internal-stage", choices=("geometry", "full"))
    args = parser.parse_args()
    if args.internal_stage:
        stage(args.config, args.output, args.internal_stage)
        return
    output = run_path(args.output)
    config = args.config.resolve()
    action = "geometry" if args.geometry_only else "full"
    with compute_lock():
        initial_free = shutil.disk_usage(ROOT).free
        require(initial_free >= 16*GIB, "M4A scoped 16 GiB disk reserve is unavailable")
        tracked = sum(allocated_bytes(ROOT / directory) for directory in ("results", ".m2-work"))
        require(tracked < 2*GIB, "M4A aggregate generated-data limit")
        output.mkdir(parents=True, exist_ok=False)
        saved = output / "input.json"
        saved.write_bytes(config.read_bytes())
        environment = runtime_env()
        command = [sys.executable, "-m", "cad.m4", "--config", str(saved), "--output",
                   str(output), "--internal-stage", action]
        log = output / "stage.log"
        run = supervise_m4(command, log, output, environment)
        sources = [*SOURCE.glob("*.py"), ROOT / "simulation/m3/cad.py",
                   ROOT / "simulation/m2/cad.py", ROOT / "hardware/m4/CRITERIA.md"]
        final_free = shutil.disk_usage(ROOT).free
        size = allocated_bytes(output)
        picked = {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob("*")) if p.is_file()}
        evidence = {"action": action, "freeze": "requirements-0.4", "free_gib_initial": initial_free/GIB,
                    "free_gib_final": final_free/GIB, "allocated_bytes": size,
                    "environment": signature(), "run": run, "artifacts": picked,
                    "source": {str(p.relative_to(ROOT)): digest(p) for p in sorted(sources)}}
        write_json(output / "manifest.json", evidence)
        print(f"{run['reason']}: {output.relative_to(ROOT)}")
        require(run["reason"] == "completed", f"Generation {run['reason']}; inspect {log}")
        require(final_free >= 16*GIB and size <= GIB//2, "M4A scoped reserve or job output limit exceeded")


if __name__ == "__main__":
    main()
