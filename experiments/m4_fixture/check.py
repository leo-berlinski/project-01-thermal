"""Regression fixture for schema checks, guarded criteria and evidence isolation."""
import csv
import json
from pathlib import Path

from experiments.m4daq import (COLUMNS, analyze, cutoff_report, interval, merge, normalize,
                               read_json, sample_rows)
from experiments.m4_fixture.make import make


def rejects(action, expected):
    try:
        action()
    except ValueError as exc:
        assert expected in str(exc), str(exc)
    else:
        raise AssertionError(f"expected rejection: {expected}")


def main(root):
    make(root)
    samples, campaign, cal, pred = (root/f for f in ("runs.csv","campaign.json","calibration.json","predictions.json"))
    summary, rows = analyze(samples, campaign, cal, pred)
    assert len(summary["runs"]) == 3 and summary["evidence_class"] == "synthetic"
    assert all(r["valid"] and set(r["checks"].values()) == {"pass"} for r in summary["runs"])
    assert summary["repeatability"]["investigate"] is False
    assert all(p["case"] == "pass" for run in summary["runs"] if "model_comparisons" in run
               for p in run["model_comparisons"].values())
    assert interval(69.5,1.0,upper=70.) == "inconclusive"
    assert interval(71.5,.8,upper=70.) == "fail"

    changed = read_json(pred)
    changed["training_run_ids"].append("SYN-HIGH-01")
    invalid = root/"invalid_predictions.json"
    invalid.write_text(json.dumps(changed))
    rejects(lambda: analyze(samples, campaign, cal, invalid), "held-out run in training")

    swapped = read_json(cal)
    swapped["evidence_class"] = "physical"
    mixed = root/"mixed_calibration.json"
    mixed.write_text(json.dumps(swapped))
    rejects(lambda: analyze(samples, campaign, mixed), "evidence class conflict")
    malformed = root/"bad_rows.csv"
    malformed.write_text(samples.read_text()+"SYN-HIGH-01,0,"+",".join([""]*(len(COLUMNS)-2))+"\n")
    rejects(lambda: sample_rows(malformed), "timestamps must be")

    changed_rows = root/"unstable.csv"
    with samples.open() as source, changed_rows.open("w", newline="") as out:
        writer = csv.DictWriter(out, COLUMNS)
        writer.writeheader()
        for row in csv.DictReader(source):
            if row["run_id"] == "SYN-HIGH-01" and row["t_s"] == "420":
                row.update(heater_v="3", heater_a="0.5")
            writer.writerow(row)
    stable_result, _ = analyze(changed_rows, campaign, cal, pred)
    assert stable_result["runs"][0]["valid"] is False
    assert "variation exceeds" in stable_result["runs"][0]["invalid_reasons"][0]

    thermostat = cutoff_report(sample_rows(root/"cutoff.csv")["SYN-TRIP-01"],
                               read_json(cal)["channels"], 5, 1.3, .1)
    assert thermostat["observed_off_s"] == 5 and thermostat["remained_off_in_trace"]
    assert thermostat["observed_peak_c"] == 63.8 and thermostat["peak_screen"] == "pass"

    instrument = root/"logger.tsv"
    instrument.write_text("Time\tT1\tT3\n2026-01-01T00:00:00+0000\t29.0\t25.0\n"
                          "2026-01-01T00:00:02+0000\t29.1\t25.1\n")
    mapping, converted = root/"map.json", root/"normalized.csv"
    mapping.write_text(json.dumps({"run_id": "SYN-MAP", "delimiter": "\t",
        "time_format": "%Y-%m-%dT%H:%M:%S%z", "columns": {"t_s": "Time", "case_c": "T1", "inlet_c": "T3"}}))
    normalize(instrument, mapping, converted)
    assert sample_rows(converted)["SYN-MAP"][-1]["t_s"] == 2
    supplement = root/"meter.csv"
    with supplement.open("w", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerow(dict(run_id="SYN-MAP", t_s=1.8, heater_v=9, heater_a=1))
    joined = root/"joined.csv"
    merge(converted, supplement, joined, .5)
    assert sample_rows(joined)["SYN-MAP"][1]["heater_a"] == 1.
    rejects(lambda: merge(converted, supplement, root/"unmatched.csv", .1), "excessive skew")
    print("PASS: steady acceptance, both model paths, synthetic segregation, duplicate time, cutoff, TSV and skew merge")


if __name__ == "__main__":
    import sys
    main(Path(sys.argv[1]))
