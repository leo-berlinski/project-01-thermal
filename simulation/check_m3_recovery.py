"""Replay M3 validation failure, process-group timeout, checkpoint refusal and recovery."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from time import sleep

from simulation.m2.__main__ import ROOT, run_path
from simulation.m2.common import digest, write_json


def invoke(config, output, *options, expected=0):
    result = subprocess.run([sys.executable, "-m", "simulation.m3", "run",
                             str(config), str(output), *options], cwd=ROOT,
                            capture_output=True, text=True, check=False, timeout=320)
    if result.returncode != expected:
        raise RuntimeError(f"Unexpected M3 exit {result.returncode}: {result.stderr}")
    return result.stderr.strip()


def recovery(output):
    configs = ROOT / "simulation/m3/configs"
    invalid = output / "invalid"
    invalid_error = invoke(configs / "invalid_v1.json", invalid, expected=2)
    invalid_state = json.loads((invalid / "run_state.json").read_text())
    if invalid_state["status"] != "invalid_input":
        raise RuntimeError("Invalid M3 input was not logged")
    variant = configs / "variant_v1.json"
    case = output / "restart"
    timeout_error = invoke(variant, case, "--fixture-timeout", expected=2)
    state = json.loads((case / "run_state.json").read_text())
    failure = state["attempts"][-1]
    if failure["reason"] != "timeout" or not failure["all_group_members_stopped"]:
        raise RuntimeError("M3 timeout fixture left a running process")
    heartbeat = case / failure["log"]
    heartbeat = heartbeat.parent / "products" / "heartbeat"
    before = heartbeat.read_bytes()
    sleep(.12)
    if heartbeat.read_bytes() != before:
        raise RuntimeError("Timed-out descendant kept writing heartbeat")
    checkpoint = case / "cad" / "cad.json"
    valid = checkpoint.read_bytes()
    try:
        checkpoint.write_bytes(valid + b"\n")
        tamper_error = invoke(variant, case, "--resume", expected=2)
        if "checkpoint changed" not in tamper_error:
            raise RuntimeError("M3 resume did not reject a changed checkpoint")
    finally:
        checkpoint.write_bytes(valid)
    invoke(variant, case, "--resume")
    replay = json.loads((case / "manifest.json").read_text())
    archive = ROOT / "results/m3/variant"
    archived = json.loads((archive / "manifest.json").read_text())
    counts = check_replay(replay, case, archived, archive)
    return {"status": "passed", "invalid_input": invalid_state, "invalid_diagnostic": invalid_error,
            "timeout": failure, "timeout_diagnostic": timeout_error, "heartbeat_stopped": True,
            "fixture_log": (case / failure["log"]).read_text(), "tamper_diagnostic": tamper_error,
            "replayed_and_matched_artifact_counts": counts,
            "resumed_status": replay["status"]}


def check_replay(replay, case, archived, archive):
    if replay["source_sha256"] != archived["source_sha256"]:
        raise RuntimeError("Replay source differs")
    different = [(stage, name) for stage, paths in archived["files"].items() for name, expected in paths.items()
                 if replay["files"][stage][name] != expected]
    assembly = ("cad", "step/assembly.step")
    if different not in ([], [assembly]):
        raise RuntimeError(f"Unexpected regenerated M3 artifact differences: {different}")
    # OCCT emits color presentation entities from an independently ordered map.
    # Require byte equality of every STEP entity before that table, and verify
    # trusted external digests and the independently regenerated CAD measurement record.
    archived_step = archive.joinpath(*assembly)
    replayed_step = case.joinpath(*assembly)
    if digest(archived_step) != archived["files"]["cad"][assembly[1]] or digest(replayed_step) != replay["files"]["cad"][assembly[1]]:
        raise RuntimeError("Assembly STEP does not match its own manifest")
    marker = b" = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION("
    original, replayed = archived_step.read_bytes(), replayed_step.read_bytes()
    first = [content.split(marker, 1)[0].rsplit(b"\n", 1)[0] for content in (original, replayed)]
    if different and (marker not in original or marker not in replayed or first[0] != first[1]):
        raise RuntimeError("Regenerated assembly STEP differs before presentation records")
    return {"cad_artifacts": len(replay["files"]["cad"]), "analysis_artifacts": len(replay["files"]["analysis"]),
            "byte_identical": sum(map(len, replay["files"].values())) - len(different),
            "assembly_geometry_and_measurements_match": True, "assembly_presentation_order_differs": bool(different)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    output = run_path(args.scratch)
    output.mkdir(parents=True, exist_ok=False)
    write_json(run_path(args.evidence), recovery(output))


if __name__ == "__main__":
    main()
