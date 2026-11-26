"""Exercise invalid input, process-group timeout, hash refusal and a valid restart."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from .m2.common import require, write_json

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def call(config, output, *args, expect):
    command = [sys.executable, "-m", "simulation.m2", "run",
               str(config.relative_to(ROOT)), str(output.relative_to(ROOT)), *args]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=30)
    require(result.returncode == expect, f"Expected exit {expect}, got {result.returncode}: {result.stderr}")
    return {"command": command, "exit": result.returncode, "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()}


def exercise(work, nominal_manifest):
    config_root = ROOT / "simulation" / "m2" / "configs"
    nominal = config_root / "coupon_v1.json"
    bad = work / "invalid"
    timeout = work / "timeout"
    events = {"invalid": call(config_root / "invalid_gap_v1.json", bad, expect=2)}
    invalid_state = read(bad / "run_state.json")
    require(invalid_state["status"] == "invalid_input"
            and {p.name for p in bad.iterdir()} == {"run_state.json"}, "Invalid input reached CAD")
    events["invalid"].update(state=invalid_state, only_run_state_created=True)

    events["timeout"] = call(nominal, timeout, "--fixture-timeout-after-cad", expect=2)
    before = read(timeout / "run_state.json")
    attempt = before["attempts"][-1]
    require(before["status"] == "timeout" and set(before["completed"]) == {"cad"},
            "Timeout was not recorded after CAD completion")
    require(attempt["all_group_members_stopped"] and attempt["exit_code"] == -15,
            "Timeout did not terminate the supervised group normally")
    attempt_folder = timeout / attempt["attempt_directory"]
    heartbeat = attempt_folder / "heartbeat"
    initial_heartbeat = heartbeat.read_bytes()
    time.sleep(.25)
    require(heartbeat.read_bytes() == initial_heartbeat, "Fixture worker heartbeat continued")
    events["timeout"].update(state=before, stage_log=(attempt_folder / "stage.log").read_text(),
                             heartbeat_stopped=True)

    cad = timeout / "solid.step"
    original = cad.read_bytes()
    cad.write_bytes(original + b"\n")
    try:
        events["tamper"] = call(nominal, timeout, "--resume", expect=2)
        require("Completed cad artifacts changed" in events["tamper"]["stderr"],
                "Resume did not reject the intentional checkpoint change")
    finally:
        cad.write_bytes(original)

    events["resume"] = call(nominal, timeout, "--resume", expect=0)
    recovered = read(timeout / "manifest.json")
    require(recovered["stages"] == read(nominal_manifest)["stages"], "Recovery artifact hashes differ")
    require(sum(a["stage"] == "cad" for a in recovered["attempts"]) == 1, "Recovery unexpectedly repeated CAD")
    events["resume"].update(matches_nominal_stage_hashes=True, retained_original_cad=True,
                            attempts=recovered["attempts"])
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="New working folder inside .m2-work")
    parser.add_argument("--evidence", type=Path, help="Optional new or existing JSON evidence file in the repository")
    parser.add_argument("--nominal", type=Path, default=ROOT / "results" / "m2" / "nominal" / "manifest.json")
    args = parser.parse_args()
    work = args.work.resolve()
    scratch = ROOT / ".m2-work"
    if work == scratch or not work.is_relative_to(scratch):
        parser.error("Working folder must be a subdirectory of .m2-work")
    if args.evidence is not None and not args.evidence.resolve().is_relative_to(ROOT):
        parser.error("Evidence must stay in the repository")
    work.mkdir(parents=True, exist_ok=False)
    evidence = exercise(work, args.nominal)
    if args.evidence is not None:
        args.evidence.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.evidence, evidence)
    print("Invalid input rejected; fixture worker stopped; tampering rejected; recovery matched nominal hashes.")


if __name__ == "__main__":
    main()
