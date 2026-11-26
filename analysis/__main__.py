"""Command line entry points for versioned Project 01 analysis."""

import argparse
from contextlib import redirect_stderr
import csv
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent


def write_json(path, payload):
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n")


def write_csv(path, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def hashes(paths):
    return {str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path):
            sha256(path.read_bytes()).hexdigest() for path in paths}


def execute(config_path, output):
    """Stage results until the analysis and figure generation succeed."""
    from .config import load_config

    config = load_config(config_path)
    from .study import PAPER_DATA, run_study

    summary, rows, scenarios, literature = run_study(config)
    if not all(item["pass"] for item in summary["benchmarks"].values()):
        raise ArithmeticError("closed-form M1 benchmarks failed")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix=".m1-") as destination:
        staging = Path(destination)
        write_json(staging / "summary.json", summary)
        write_csv(staging / "design_grid.csv", rows)
        write_csv(staging / "sensitivity.csv", scenarios)
        write_csv(staging / "fan_comparison.csv", summary["fan_comparison"])
        write_csv(staging / "published_thermal_comparison.csv", literature)
        # Importing pyplot can scan installed fonts and initialize a cache.
        from .plots import write_figures

        write_figures(staging, config, summary, rows, scenarios, literature)
        git = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=False,
        )
        manifest = {
            "schema_version": 1,
            "stage": "m1-reduced-order",
            "stage_status": "complete",
            "requirements_revision": config.raw["requirements_revision"],
            "configuration_id": config.raw["design_id"],
            "command_arguments": ["python", "-m", "analysis", "m1", "--config", str(config_path),
                                  "--output", str(output)],
            "base_git_head": git.stdout.strip() or None,
            "software": {
                "python": sys.version.split()[0],
                **{name: version(name) for name in ("numpy", "scipy", "matplotlib")},
            },
            "input_sha256": hashes([config.path, config.fan_path, *(item[0] for item in config.alternatives),
                                    PAPER_DATA, ROOT / "uv.lock",
                                    ROOT / "analysis" / "M1_CRITERIA.md"]),
            "source_sha256": hashes(sorted((ROOT / "analysis").glob("*.py"))),
            "outputs_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                               for path in sorted(staging.iterdir())},
        }
        write_json(staging / "manifest.json", manifest)
        # Invalidate the old completion marker before replacing the recorded files.
        (output / "manifest.json").unlink(missing_ok=True)
        for path in sorted(staging.iterdir()):
            if path.name != "manifest.json":
                path.replace(output / path.name)
        (staging / "manifest.json").replace(output / "manifest.json")
    print(f"{summary['baseline_id']} exported to {output}")
    print(f"{len(rows)} designs evaluated, {summary['counts']['screen_pass']} nominal screens passed")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    m1 = sub.add_parser("m1", help="run the M1 analysis and export results and figures")
    m1.add_argument("--config", type=Path, default=Path("analysis/configs/m1_v1.json"))
    m1.add_argument("--output", type=Path, default=Path("results/m1"))
    args = parser.parse_args(argv)
    try:
        # Keep Python stage notices on the progress stream. Subprocesses must
        # capture their own output because this only redirects Python stderr.
        with redirect_stderr(sys.stdout):
            return execute(args.config, args.output)
    except (OSError, ValueError, ArithmeticError, KeyError) as error:
        print(json.dumps({"stage": args.stage, "status": "failed", "error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
