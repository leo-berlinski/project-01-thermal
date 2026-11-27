"""Normalize M4 bench logger exports, reduce steady data and plot by run.

Input CSV uses degree Celsius, seconds, volts, amperes, pascals and revolutions
per minute. An explicit evidence class prevents synthetic fixtures from entering
a physical run set.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from math import hypot, isfinite, sqrt
from pathlib import Path
from statistics import mean

COLUMNS = ("run_id", "t_s", "case_c", "base_c", "inlet_c", "outlet_c", "heater_v",
           "heater_a", "fan_v", "fan_a", "fan_rpm", "dp_pa", "event")
TEMP = ("case_c", "base_c", "inlet_c", "outlet_c")
ELEC = ("heater_v", "heater_a", "fan_v", "fan_a")
NUMERIC = (*TEMP, *ELEC, "fan_rpm", "dp_pa")
ROLES = {"calibration", "held-high", "held-low", "repeat-high", "commission", "cutoff", "excluded-attempt"}
CUTOFF_EVENTS = {"trip", "abort", "source_off", "high_temperature", "guard_fault", "fan_stop"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text())


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_number(value, where):
    try:
        item = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{where}: invalid number {value!r}") from None
    require(isfinite(item), f"{where}: finite numbers required")
    return item


def sample_rows(path):
    by_id = {}
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == COLUMNS, f"{path}: unexpected canonical header")
        for line, row in enumerate(reader, 2):
            require(None not in row and all(x is not None for x in row.values()), f"{path}:{line}: wrong column count")
            run = row["run_id"]
            require(run and run.strip() == run, f"{path}:{line}: missing or malformed run ID")
            sample = {"t_s": parse_number(row["t_s"], f"{path}:{line}:t_s"), "event": row["event"]}
            for key in NUMERIC:
                sample[key] = parse_number(row[key], f"{path}:{line}:{key}") if row[key] else None
            sequence = by_id.setdefault(run, [])
            require(sample["t_s"] >= 0 and (not sequence or sample["t_s"] > sequence[-1]["t_s"]),
                    f"{run}: timestamps must be nonnegative and strictly increasing")
            sequence.append(sample)
    require(by_id, "No samples")
    return by_id


def normalize(source, mapping, destination):
    """Decode a known CSV/TSV export. A mapping owns time-zone and channel names."""
    settings = read_json(mapping)
    run = settings["run_id"]
    fields = settings["columns"]
    require(set(fields) <= set(COLUMNS)-{"run_id"}, "unknown mapped canonical fields")
    require({"t_s", "case_c", "inlet_c"} <= set(fields), "missing required acquisition mapping")
    sep = settings.get("delimiter", ",")
    require(sep in {",", "\t", ";"}, "unsupported delimiter")
    origin = None
    records = []
    with source.open(newline="", encoding=settings.get("encoding", "utf-8-sig")) as stream:
        for _ in range(settings.get("skip_lines", 0)):
            next(stream)
        reader = csv.DictReader(stream, delimiter=sep)
        require(all(name in (reader.fieldnames or ()) for name in fields.values()), "source headers differ from mapping")
        for row in reader:
            mapped = {key: row[value].strip() for key, value in fields.items()}
            if settings.get("time_format"):
                clock = datetime.strptime(mapped["t_s"], settings["time_format"])
                if clock.tzinfo is None:
                    require(settings.get("naive_clock_is_utc") is True, "logger clock offset must be explicit")
                    clock = clock.replace(tzinfo=timezone.utc)
                origin = clock if origin is None else origin
                mapped["t_s"] = (clock-origin).total_seconds()
            else:
                mapped["t_s"] = parse_number(mapped["t_s"], "time") * settings.get("seconds_per_tick", 1.)
            records.append({"run_id": run, **mapped})
    require(records, "Logger export contains no samples")
    with destination.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, COLUMNS)
        writer.writeheader()
        writer.writerows(records)
    sample_rows(destination)


def merge(base, supplemental, destination, max_skew_s):
    """Merge separately logged electrical readings against existing logger rows.

    A reading can match exactly one nearest row. Refuse ties, collisions and
    readings outside the explicit skew limit. Record actual skew in the sidecar.
    """
    measured = sample_rows(base)
    additions = sample_rows(supplemental)
    require(set(additions) <= set(measured), "supplemental run ID was not in logger data")
    require(0 <= max_skew_s <= 5, "merge skew must be in [0, 5] seconds")
    audit = []
    for id, rows in additions.items():
        used = set()
        for external in rows:
            distances = sorted((abs(r["t_s"]-external["t_s"]), i) for i, r in enumerate(measured[id]))
            difference, index = distances[0]
            one = measured[id][index]
            require(difference <= max_skew_s and (len(distances) == 1 or difference < distances[1][0])
                    and index not in used, f"{id}: ambiguous supplement match or excessive skew")
            used.add(index)
            for key in (*NUMERIC, "event"):
                if external[key] is not None and external[key] != "":
                    require(one[key] is None or one[key] == "", f"{id}: refusing to overwrite {key}")
                    one[key] = external[key]
            audit.append({"run_id": id, "logger_s": one["t_s"], "external_s": external["t_s"]})
    with destination.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, COLUMNS)
        writer.writeheader()
        for id, rows in measured.items():
            writer.writerows({"run_id": id, **row} for row in rows)
    write_json(destination.with_suffix(".merge.json"), {"base_sha256": file_hash(base),
               "supplement_sha256": file_hash(supplemental), "matches": audit})


def write_json(path, data):
    with path.open("w") as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def slope_per_min(t, values):
    tm, vm = mean(t), mean(values)
    return 60 * sum((x-tm)*(y-vm) for x, y in zip(t, values, strict=True))/sum((x-tm)**2 for x in t)


def time_mean(t, values):
    return sum((b-a)*(u+v)/2 for a, b, u, v in zip(t[:-1], t[1:], values[:-1], values[1:], strict=True))/(t[-1]-t[0])


def uncertainty(settings, value):
    absolute = float(settings["u_abs"])
    relative = float(settings.get("u_rel", 0.0))
    require(isfinite(absolute) and isfinite(relative) and absolute > 0 and relative >= 0,
            "uncertainty terms must be positive standard uncertainties")
    return hypot(absolute, value * relative)


def corrected(rows, inputs):
    for row in rows:
        for field, props in inputs.items():
            if row[field] is not None:
                gain, offset = float(props.get("gain", 1)), float(props.get("offset", 0))
                require(isfinite(gain) and gain > 0 and isfinite(offset), f"{field}: calibration coefficients invalid")
                row[field] = row[field]*gain+offset


def interval(value, expanded, lower=-float("inf"), upper=float("inf")):
    lo, hi = value-expanded, value+expanded
    if lo >= lower and hi <= upper:
        return "pass"
    if hi < lower or lo > upper:
        return "fail"
    return "inconclusive"


def calculate_steady(id, definition, rows, config):
    result = {"id": id, "role": definition["role"], "valid": False, "invalid_reasons": []}
    lo, hi = definition["steady_s"]
    times = [r["t_s"] for r in rows]
    window = [r for r in rows if lo <= r["t_s"] <= hi]
    t = [r["t_s"] for r in window]
    issues = result["invalid_reasons"]
    if any(r["event"] in CUTOFF_EVENTS for r in rows if r["t_s"] <= hi):
        issues.append("pre-window or window protective/abort event")
    if len(t) < 6 or t[0] != lo or t[-1] != hi or hi-lo < 300 or any(b-a > 60 for a, b in zip(t, t[1:])):
        issues.append("steady window needs 6 paired readings, 300 s, matching endpoints and gaps <=60 s")
    if any(r[channel] is None for r in window for channel in ("case_c", "inlet_c")):
        issues.append("case and inlet readings are required at all selected times")
    if lo < times[0] or hi > times[-1] or hi <= lo:
        issues.append("window outside data or reversed")
    if definition["role"] in {"held-high", "repeat-high"}:
        source, inlet = rows[0]["case_c"], rows[0]["inlet_c"]
        if not definition.get("independent_cold_start") or source is None or inlet is None or abs(source-inlet) > 2:
            issues.append("high-power run lacks a documented independent cold start within 2 K")
    if issues:
        return result
    endpoints = (window[0], window[-1])
    if any(r[field] is None or r[field] <= 0 for r in endpoints for field in ("heater_v", "heater_a")):
        issues.append("positive heater terminal V and I required at both endpoints")
        return result
    electrical = [r for r in window if r["heater_v"] is not None or r["heater_a"] is not None]
    if any(r[field] is None or r[field] <= 0 for r in electrical for field in ("heater_v", "heater_a")):
        issues.append("in-window electrical readings must be complete positive V/I pairs")
        return result
    powers = [r["heater_v"]*r["heater_a"] for r in electrical]
    if (max(powers)-min(powers))/mean(powers) > .05:
        issues.append("observed in-window power variation exceeds 5%")
    p = time_mean([r["t_s"] for r in electrical], powers)
    x = [r["case_c"] for r in window]
    y = [r["inlet_c"] for r in window]
    sx = slope_per_min(t, x)
    sy = slope_per_min(t, y)
    if abs(sx) > .2 or abs(sy) > .2:
        issues.append("case or inlet slope exceeds 0.2 K/min")
    if issues:
        return result
    tc, ti = time_mean(t, x), time_mean(t, y)
    rise = tc-ti
    resistance = rise/p
    cal = config["channels"]
    k = float(config["coverage_factor"])
    rho = float(config["rho_case_inlet"])
    require(isfinite(k) and k >= 1 and -1 <= rho <= 1, "invalid uncertainty coverage or correlation")
    uc, ui = uncertainty(cal["case_c"], tc), uncertainty(cal["inlet_c"], ti)
    ud = sqrt(max(0, uc**2+ui**2-2*rho*uc*ui))
    point_u = [hypot(r["heater_a"] * uncertainty(cal["heater_v"], r["heater_v"]),
                     r["heater_v"] * uncertainty(cal["heater_a"], r["heater_a"])) for r in electrical]
    up = max(point_u)
    ur = hypot(ud/p, rise*up/p**2)
    lower, upper = (9, 11) if definition["role"] == "held-low" else (18, 22)
    checks = {"power_band": interval(p, k*up, lower, upper),
              "inlet_band": interval(ti, k*ui, 20, 30),
              "uncertainty_capability": ("pass" if k*uc <= 2 and k*ud <= 2 and k*up/p <= .05 else "fail")}
    if definition["role"] != "held-low":
        checks |= {"case_ceiling": interval(tc, k*uc, upper=70),
                   "resistance_ceiling": interval(resistance, k*ur, upper=2)}
    result.update(valid=True, points=len(t), steady_s=[lo, hi], heater_w=p, u_heater_w=k*up,
                  case_c=tc, u_case_k=k*uc, inlet_c=ti, u_inlet_k=k*ui, rise_k=rise,
                  u_rise_k=k*ud, apparent_k_w=resistance, u_apparent_k_w=k*ur,
                  case_slope_k_min=sx, inlet_slope_k_min=sy, checks=checks)
    for other in ("base_c", "outlet_c", "fan_rpm", "dp_pa"):
        values = [r[other] for r in window]
        if all(v is not None for v in values):
            result[other] = time_mean(t, values)
    if all(endpoints[0][key] is not None for key in ("fan_v", "fan_a")):
        v, a = endpoints[0]["fan_v"], endpoints[0]["fan_a"]
        require(v > 0 and a > 0 and all(key in cal for key in ("fan_v", "fan_a")), "invalid fan electrical reading or calibration")
        w = v*a
        u = k*hypot(a*uncertainty(cal["fan_v"], v), v*uncertainty(cal["fan_a"], a))
        result.update(fan_w=w, u_fan_w=u, fan_power_check=interval(w, u, upper=5))
    return result


def compare_model(result, prediction):
    require(prediction["flow_evidence"].strip() and prediction["boundary_provenance"].strip(),
            "independent flow and boundary provenance required")
    lo, hi = map(float, prediction["rise_k"])
    extra = float(prediction["u_prediction_k"])
    require(all(isfinite(value) for value in (lo, hi, extra)) and 0 <= lo <= hi and extra >= 0,
            "malformed prediction interval")
    center = (lo+hi)/2-result["rise_k"]
    e_u = (hi-lo)/2+hypot(extra, result["u_rise_k"])
    guard = max(4., .2*abs(result["rise_k"]))
    return {"case": interval(center, e_u, -guard, guard), "signed_error_k": center,
            "error_half_width_k": e_u, "tolerance_k": guard, "predicted_rise_k": [lo, hi],
            "flow_evidence": prediction["flow_evidence"],
            "boundary_provenance": prediction["boundary_provenance"]}


def analyze(samples, campaign, calibration, predictions=None):
    runs = sample_rows(samples)
    configuration = read_json(campaign)
    probes = read_json(calibration)
    evidence = configuration["evidence_class"]
    require(evidence in {"synthetic", "physical"}, "evidence_class must be explicit")
    require(probes["evidence_class"] == evidence, "calibration evidence class conflict")
    definitions = configuration["runs"]
    require(set(runs) == set(definitions), "sample and manifest run IDs differ")
    for definition in definitions.values():
        require(definition["role"] in ROLES, "unknown run role")
    for names in ("held-high", "repeat-high", "held-low"):
        require(sum(d["role"] == names for d in definitions.values()) <= 1, f"duplicate role {names}")
    held = {id for id, d in definitions.items() if d["role"].startswith("held-")}
    overlap = held & set(probes["calibration_run_ids"])
    require(not overlap, f"held-out IDs used in calibration: {sorted(overlap)}")
    if evidence == "physical":
        record = configuration["freeze_id"]
        require(record.strip() and configuration["operator"].strip() and configuration["as_built_rev"].strip(),
                "physical data require a freeze, operator and as-built revision")
        require(all(d.get("raw_reference","").strip() for d in definitions.values()), "physical raw reference missing")
    reference = read_json(predictions) if predictions else None
    if reference:
        require(reference["evidence_class"] == evidence and reference["freeze_id"] == configuration["freeze_id"],
                "prediction provenance does not match campaign")
        require(set(reference["runs"]) <= held, "model comparisons must be held out")
        require(not held & set(reference["training_run_ids"]), "prediction uses held-out run in training")
    excluded = [{"run_id": id, "reason": definition.get("exclusion_reason", "")}
                for id, definition in definitions.items() if definition["role"] == "excluded-attempt"]
    require(all(entry["reason"].strip() for entry in excluded), "excluded-attempt needs a reason")
    output = {"evidence_class": evidence, "runs": [], "excluded_attempts": excluded, "sample_sha256": file_hash(samples),
              "campaign_sha256": file_hash(campaign), "calibration_sha256": file_hash(calibration)}
    if predictions:
        output["predictions_sha256"] = file_hash(predictions)
    for id, rows in runs.items():
        corrected(rows, probes["channels"])
        definition = definitions[id]
        if definition["role"] not in {"held-high", "repeat-high", "held-low"}:
            continue
        item = calculate_steady(id, definition, rows, probes)
        if item["valid"] and id in held:
            item["model_comparisons"] = {"evidence": "inconclusive: no independent prediction and flow range"}
            if reference and id in reference["runs"]:
                item["model_comparisons"] = {name: compare_model(item, prediction)
                                             for name, prediction in reference["runs"][id].items()}
        output["runs"].append(item)
    high = [i for i in output["runs"] if i["valid"] and i["role"] in {"held-high", "repeat-high"}]
    if len(high) == 2:
        a, b = high
        difference = abs(a["apparent_k_w"]-b["apparent_k_w"])
        expanded = hypot(a["u_apparent_k_w"], b["u_apparent_k_w"])
        output["repeatability"] = {"difference_k_w": difference, "u_difference_k_w": expanded,
                                   "investigate": difference > max(.2, expanded)}
    return output, runs


def cutoff_report(rows, calibrated, event_s, t_u, off_w):
    """Determine observed interruption, peak and timing. Reset tests are manual."""
    for r in rows:
        corrected([r], calibrated)
    after = [r for r in rows if r["t_s"] >= event_s]
    require(len(after) >= 3 and all(r["case_c"] is not None for r in after), "cutoff peak data missing")
    require(all(r["heater_v"] is not None and r["heater_a"] is not None for r in after), "cutoff electrical data missing")
    peak = max(after, key=lambda r: r["case_c"])
    off = next((r for r in after if r["heater_v"]*r["heater_a"] <= off_w), None)
    before = [r for r in rows if r["t_s"] < event_s and r["heater_v"] is not None and r["heater_a"] is not None]
    require(before and before[-1]["heater_v"]*before[-1]["heater_a"] > off_w, "no synchronized pretrip heater power")
    gaps = [b["t_s"]-a["t_s"] for a,b in zip(after, after[1:])]
    return {"observed_peak_c": peak["case_c"], "u_peak_k": t_u,
            "peak_time_s": peak["t_s"], "maximum_record_gap_s": max(gaps),
            "observed_off_s": off["t_s"] if off else None,
            "remained_off_in_trace": bool(off) and all(r["heater_v"]*r["heater_a"] <= off_w for r in after
                                                       if r["t_s"] >= off["t_s"]),
            "peak_screen": interval(peak["case_c"], t_u, upper=80)}


def plot(runs, summary, output):
    import matplotlib.pyplot as plt
    fig, (temp, power) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout="constrained")
    fig.suptitle(f"M4 bench reduction | {summary['evidence_class'].upper()}", weight="bold")
    for id, rows in runs.items():
        keys = [r for r in rows if r["case_c"] is not None and r["inlet_c"] is not None]
        temp.plot([r["t_s"]/60 for r in keys], [r["case_c"]-r["inlet_c"] for r in keys], label=id)
        paired = [r for r in rows if r["heater_v"] is not None and r["heater_a"] is not None]
        power.plot([r["t_s"]/60 for r in paired], [r["heater_v"]*r["heater_a"] for r in paired], ".-")
    for ax in (temp, power):
        ax.grid(alpha=.25)
    temp.set_ylabel("Case rise (K)")
    temp.legend(loc="best", fontsize=8)
    power.set(xlabel="Run elapsed time (min)", ylabel="Terminal power (W)")
    fig.savefig(output, dpi=155)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    norm = sub.add_parser("normalize")
    norm.add_argument("source", type=Path)
    norm.add_argument("mapping", type=Path)
    norm.add_argument("output", type=Path)
    addon = sub.add_parser("merge")
    addon.add_argument("base", type=Path)
    addon.add_argument("supplement", type=Path)
    addon.add_argument("output", type=Path)
    addon.add_argument("--max-skew-s", type=float, required=True)
    reduction = sub.add_parser("reduce")
    for name in ("samples", "campaign", "calibration", "output"):
        reduction.add_argument(name, type=Path)
    reduction.add_argument("--predictions", type=Path)
    reduction.add_argument("--plot", action="store_true")
    cutoff = sub.add_parser("cutoff")
    for name in ("samples", "calibration", "output"):
        cutoff.add_argument(name, type=Path)
    cutoff.add_argument("--run-id", required=True)
    cutoff.add_argument("--event-s", type=float, required=True)
    cutoff.add_argument("--u-peak-k", type=float, required=True)
    cutoff.add_argument("--off-w", type=float, required=True)
    args = parser.parse_args()
    if args.mode == "normalize":
        normalize(args.source, args.mapping, args.output)
    elif args.mode == "merge":
        merge(args.base, args.supplement, args.output, args.max_skew_s)
    elif args.mode == "cutoff":
        probes = read_json(args.calibration)
        require(args.u_peak_k > 0 and args.off_w > 0, "cutoff uncertainty and power floor must be positive")
        summary = cutoff_report(sample_rows(args.samples)[args.run_id], probes["channels"],
                                args.event_s, args.u_peak_k, args.off_w)
        write_json(args.output, {"evidence_class": probes["evidence_class"], "run_id": args.run_id,
                                 "sample_sha256": file_hash(args.samples), **summary})
    else:
        summary, rows = analyze(args.samples, args.campaign, args.calibration, args.predictions)
        args.output.mkdir(parents=True, exist_ok=False)
        write_json(args.output/"summary.json", summary)
        if args.plot:
            plot(rows, summary, args.output/"thermal_runs.png")


if __name__ == "__main__":
    main()
