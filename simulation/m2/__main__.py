"""Supervised, restartable CAD → mesh → benchmarks → plots."""
import argparse
from contextlib import contextmanager
import ctypes
from hashlib import sha256
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
from time import monotonic, sleep, time

import psutil

from .common import digest, require, write_json
from .config import load, parse

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent
WORK = ROOT / ".m2-work"
GIB = 1024**3
MAX_CAMPAIGN_S = 300
MAX_STAGE_S = 60
STAGES = {
    "cad": ("cad.json", "solid.step", "fluid.step", "cover.step", "assembly.step",
            "cht_assembly.step", "coupon_drawing.pdf"),
    "mesh": ("mesh.json", "mesh_1.msh", "mesh_2.msh", "mesh_4.msh"),
    "solver": ("benchmarks.json", "fields_1.npz", "fields_2.npz", "fields_4.npz"),
    "plots": ("cad.png", "mesh.png", "thermal.png", "profiles.png", "convergence.png", "levels.csv"),
}
REQUIRED_INPUTS = {"cad": (), "mesh": STAGES["cad"], "solver": STAGES["mesh"],
                   "plots": ("cad.json", "benchmarks.json", "fields_1.npz", "fields_4.npz")}


class RunFailure(ValueError):
    pass


def allocated_bytes(path):
    total = 0
    seen = set()
    for item in path.rglob("*"):
        try:
            if item.is_file() and not item.is_symlink():
                info = item.stat()
                key = (info.st_dev, info.st_ino)
                if key not in seen:
                    total += info.st_size
                    seen.add(key)
        except FileNotFoundError:
            # A stage can atomically publish a file while the scan is in progress.
            continue
    return total


def run_path(path):
    path = path.resolve()
    require(path.is_relative_to(ROOT) and path != ROOT, "Output path must be inside the repository")
    return path


def stamps(files):
    return {name: digest(path) for name, path in files.items()}


def signature():
    filenames = [*SOURCE.glob("*.py"), SOURCE / "M2_CRITERIA.md",
                 SOURCE / "requirements-macos-arm64-py312.txt"]
    dependencies = ("build123d", "cadquery-ocp-novtk", "gmsh", "numpy", "scipy",
                    "matplotlib", "reportlab", "psutil")
    return {"python": platform.python_version(), "platform": platform.platform(),
            "tools": {name: version(name) for name in dependencies},
            "source_sha256": stamps({str(path.relative_to(ROOT)): path for path in filenames})}


def group_members(group):
    if sys.platform == "darwin":
        # Target the process group. The Codex sandbox restricts system-wide sysctl listings.
        lookup = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True).proc_listpids
        lookup.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int]
        size = 32
        while True:
            result = (ctypes.c_int * size)()
            used = lookup(2, group, result, ctypes.sizeof(result))  # PROC_PGRP_ONLY
            if used < ctypes.sizeof(result):
                break
            size *= 2
        require(used >= 0, f"Could not list process group {group}")
        pids = (pid for pid in result if pid)
    else:
        pids = psutil.pids()
    for pid in pids:
        try:
            process = psutil.Process(pid)
            if process.status() != psutil.STATUS_ZOMBIE and os.getpgid(process.pid) == group:
                yield process
        except (ProcessLookupError, PermissionError, psutil.Error):
            continue


def terminate_group(process):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            break
        deadline = monotonic() + .35
        while monotonic() < deadline:
            process.poll()
            if not list(group_members(process.pid)):
                return
            sleep(.025)
    process.wait(timeout=2)
    require(not list(group_members(process.pid)), "Process group survived cancellation")


def footprint(directory):
    free = shutil.disk_usage(ROOT).free
    output = allocated_bytes(directory)
    total = allocated_bytes(WORK) + allocated_bytes(ROOT / "results" / "m2")
    require(free >= 20 * GIB and output <= GIB // 2 and total <= 2 * GIB, "Disk or generated output limit")
    return free, output


def supervise(command, log_path, run_dir, budget, env):
    start = monotonic()
    peak_rss = 0
    cpu_seconds = 0
    reason = "started"
    code = None
    remaining, size = footprint(run_dir)
    with log_path.open("w") as log:
        child = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                 env=env, start_new_session=True)
        try:
            while True:
                code = child.poll()
                rss = 0
                cpu_total = 0.0
                for process in group_members(child.pid):
                    try:
                        rss += process.memory_info().rss
                        cpu = process.cpu_times()
                        cpu_total += cpu.user + cpu.system + cpu.children_user + cpu.children_system
                    except psutil.Error:
                        continue
                peak_rss = max(peak_rss, rss)
                cpu_seconds = max(cpu_seconds, cpu_total)
                if rss > 4 * GIB:
                    reason = "memory_limit"
                    break
                if monotonic() - start >= budget:
                    reason = "timeout"
                    break
                remaining, size = footprint(run_dir)
                if code is not None:
                    reason = "completed" if code == 0 else "failed"
                    if list(group_members(child.pid)):
                        reason = "surviving_children"
                    break
                sleep(.04)
        except KeyboardInterrupt:
            reason = "cancelled"
        except (ValueError, OSError) as error:
            reason = str(error)
        finally:
            terminate_group(child)
            code = child.wait()
    try:
        remaining, size = footprint(run_dir)
    except ValueError as error:
        reason = str(error)
    warnings = [line.strip() for line in log_path.read_text(errors="replace").splitlines()
                if "warn" in line.lower()]
    return {"command": command, "started_unix_time": time() - (monotonic() - start),
            "wall_seconds": monotonic() - start, "peak_sampled_cpu_seconds": cpu_seconds,
            "peak_sampled_aggregate_rss_bytes": peak_rss,
            "output_size_bytes": size, "free_bytes": remaining, "exit_code": code, "reason": reason,
            "all_group_members_stopped": not list(group_members(child.pid)), "warnings": warnings}


def runtime_env():
    cache = WORK / "cache"
    return dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
                VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1", BLIS_NUM_THREADS="1",
                XDG_CACHE_HOME=str(cache), MPLCONFIGDIR=str(cache / "matplotlib"), MPLBACKEND="Agg",
                PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1", PYTHONFAULTHANDLER="1")


@contextmanager
def compute_lock():
    WORK.mkdir(exist_ok=True)
    with (WORK / "compute.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RunFailure("An M2 job already holds the local compute lock") from error
        yield


def selected_case(config_path, output, resume, fixture):
    run_dir = run_path(output)
    state_path = run_dir / "run_state.json"
    if resume:
        require(state_path.is_file(), "No saved run state to resume")
        state = json.loads(state_path.read_text())
    else:
        run_dir.mkdir(parents=True, exist_ok=False)
        state = {"attempts": [], "completed": {}, "status": "validating"}
    content = None
    try:
        content = config_path.read_bytes()
        case = parse(content)
    except (OSError, ValueError) as error:
        if not resume:
            state.update(status="invalid_input", error=str(error), input_path=str(config_path),
                         input_sha256=sha256(content).hexdigest() if content is not None else None)
            write_json(state_path, state)
        raise
    baseline = {"case_id": case.case_id, "configuration_sha256": sha256(content).hexdigest(),
                "configuration_path": os.path.relpath(config_path, ROOT),
                "requirements_revision": "0.2", "criteria_revision": 2, **signature()}
    if resume:
        require(baseline == state["baseline"], "Resume refused because inputs, platform, or source changed")
        require(digest(run_dir / "input.json") == baseline["configuration_sha256"], "Saved input changed")
        for stage, hashes in state["completed"].items():
            require(hashes == stamps({name: run_dir / name for name in STAGES[stage]}),
                    f"Completed {stage} artifacts changed")
    else:
        (run_dir / "input.json").write_bytes(content)
        state["baseline"] = baseline
    state["status"] = "running"
    write_json(state_path, state)

    for stage, outputs in STAGES.items():
        if stage in state["completed"]:
            continue
        stage_name = "timeout_fixture" if fixture and stage == "mesh" else stage
        attempt_dir = run_dir / "attempts" / f"{len(state['attempts']) + 1:02d}-{stage_name}"
        # Retain interrupted attempt state, even if the controller was forcibly stopped mid-write.
        suffix = 1
        while attempt_dir.exists():
            attempt_dir = attempt_dir.with_name(f"{attempt_dir.name}-recovered-{suffix}")
            suffix += 1
        attempt_dir.mkdir(parents=True)
        for name in REQUIRED_INPUTS[stage]:
            os.link(run_dir / name, attempt_dir / name)
        command = [sys.executable, "-m", "simulation.m2", "_stage", stage_name,
                   str(run_dir / "input.json"), str(attempt_dir)]
        remaining_budget = MAX_CAMPAIGN_S - sum(item["wall_seconds"] for item in state["attempts"])
        require(remaining_budget > 0, "Campaign time exhausted across all attempts")
        budget = min(1.0 if stage_name == "timeout_fixture" else MAX_STAGE_S, remaining_budget)
        log_path = attempt_dir / "stage.log"
        try:
            record = supervise(command, log_path, run_dir, budget, runtime_env())
        except (ValueError, OSError, RuntimeError) as error:
            with log_path.open("a") as log:
                log.write(f"Supervisor error: {error}\n")
            record = {"command": command, "reason": "supervisor_error", "exit_code": None,
                      "wall_seconds": 0.0, "error": str(error)}
        record.update(stage=stage_name, attempt_directory=str(attempt_dir.relative_to(run_dir)),
                      timeout_seconds=budget, log_sha256=digest(log_path))
        state["attempts"].append(record)
        state["status"] = record["reason"]
        if record["reason"] != "completed":
            write_json(state_path, state)
            raise RunFailure(f"{stage_name} {record['reason']} ({record['exit_code']}); see {log_path}")
        try:
            files = {name: attempt_dir / name for name in outputs}
            hashes = stamps(files)
            for name, path in files.items():
                path.replace(run_dir / name)
        except OSError as error:
            record.update(reason="publication_failed", error=str(error))
            state["status"] = record["reason"]
            write_json(state_path, state)
            raise
        state["completed"][stage] = hashes
        write_json(state_path, state)
        # Hard links are temporary stage dependencies, retained only on failures.
        for name in REQUIRED_INPUTS[stage]:
            (attempt_dir / name).unlink()

    state["status"] = "passed"
    write_json(state_path, state)
    write_json(run_dir / "manifest.json", {
        **baseline, "status": "passed", "stages": state["completed"], "attempts": state["attempts"],
        "reproduction": ".venv-m2/bin/python -m simulation.m2 run CONFIG OUTPUT",
    })


def execute_stage(stage, config, output):
    if stage == "timeout_fixture":
        heartbeat = output / "heartbeat"
        code = ("from pathlib import Path; import sys,time; "
                "p=Path(sys.argv[1]); exec('while True:\\n p.write_text(str(time.time()))\\n time.sleep(.03)')")
        child = subprocess.Popen([sys.executable, "-c", code, str(heartbeat)])
        print(f"timeout fixture worker PID {child.pid}", flush=True)
        child.wait()
        return
    case = load(config)
    if stage == "cad":
        from .cad import generate
        generate(case, output)
    elif stage == "mesh":
        from .mesh import generate
        generate(case, output)
    elif stage == "solver":
        from .solver import run
        run(case, output)
    else:
        from .plots import write
        write(case, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    run.add_argument("config", type=Path)
    run.add_argument("output", type=Path)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--fixture-timeout-after-cad", action="store_true")
    stage = sub.add_parser("_stage")
    stage.add_argument("stage", choices=[*STAGES, "timeout_fixture"])
    stage.add_argument("config", type=Path)
    stage.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "_stage":
            execute_stage(args.stage, args.config, args.output)
        else:
            signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
            with compute_lock():
                selected_case(args.config.resolve(), args.output, args.resume, args.fixture_timeout_after_cad)
            print(json.dumps({"status": "passed", "manifest": str(args.output / "manifest.json")}))
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps({"status": "error", "type": type(error).__name__, "message": str(error)}),
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
