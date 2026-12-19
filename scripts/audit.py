"""Check the released forecast table and scores from raw UCI data using only stdlib."""

import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from statistics import median
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
HOUR_SHA256 = "e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f"
TRAIN_END = datetime(2012, 7, 1)  # exclusive
START = datetime(2012, 10, 1)
STOP = datetime(2013, 1, 1)
MODELS = ("typical", "higher", "weekly")


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} — got {actual!r}, expected {expected!r}")


def read_source(path):
    if path.exists():
        content = path.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response, ZipFile(BytesIO(response.read())) as archive:
            content = archive.read("hour.csv")
    check(hashlib.sha256(content).hexdigest(), HOUR_SHA256, "UCI hour.csv SHA-256")
    source = {}
    for row in csv.DictReader(StringIO(content.decode("utf-8"))):
        stamp = datetime.fromisoformat(row["dteday"]).replace(hour=int(row["hr"]))
        check(stamp in source, False, f"Duplicate source timestamp {stamp}")
        check(all(row.values()), True, f"Complete source fields at {stamp}")
        source[stamp] = row
    return source


def verify_rows(path, source, fallback):
    valid = {}
    with path.open(newline="", encoding="utf-8") as data:
        reader = csv.DictReader(data)
        check(reader.fieldnames, ["timestamp", "actual", *MODELS, "fallback"], "CSV header")
        stamp = START
        for row in reader:
            check(row["timestamp"], stamp.isoformat(timespec="minutes"), "Calendar hour")
            check(None in row, False, f"Unexpected columns at {stamp}")
            recorded = source.get(stamp, {}).get("cnt", "")
            check(row["actual"], recorded, f"Recorded rentals at {stamp}")
            prior = source.get(stamp - timedelta(days=7))
            check(row["fallback"], "1" if prior is None else "0", f"Fallback at {stamp}")
            weekly = fallback if prior is None else int(prior["cnt"])
            forecast = {key: Decimal(row[key]) for key in MODELS}
            check(forecast["weekly"], weekly, f"Weekly lag at {stamp}")
            for key, value in forecast.items():
                if not value.is_finite() or value < 0 or value != round(value, 2):
                    raise ValueError(f"Invalid {key} forecast at {stamp}: {value}")
            if recorded:
                valid[stamp] = dict(forecast, actual=int(recorded), fallback=int(row["fallback"]))
            stamp += timedelta(hours=1)
        check(stamp, STOP, "End of held-out grid")
    return valid


def losses(actual, prediction):
    # At 3×, add two more units of loss for each rental missed.
    error = actual - prediction
    return abs(error), abs(error) + 2 * max(error, 0)


def score(rows, key):
    pairs = [(row["actual"], row[key]) for row in rows]
    equal, triple = map(sum, zip(*(losses(y, p) for y, p in pairs)))
    return {
        "mae": round(equal / len(pairs), 4),
        "loss1": equal,
        "loss3": triple,
        "under": sum(y > p for y, p in pairs),
        "over": sum(y < p for y, p in pairs),
        "exact": sum(y == p for y, p in pairs),
    }


def verify_scope(name, rows, summary):
    expected = {"n": len(rows), "fallback": sum(row["fallback"] for row in rows)}
    for model in MODELS:
        expected[model] = score(rows, model)
    check(summary[name], expected, name)
    print(f"{name} • {len(rows)} observed hours • {expected['fallback']} fallbacks")
    for model in MODELS:
        print(f"  {model:8s}", " ".join(f"{k}={v}" for k, v in expected[model].items()))


def verify_worst_day(rows, source, expected):
    dates = defaultdict(list)
    for stamp, row in rows.items():
        dates[stamp.date().isoformat()].append(stamp)
    daily = {
        day: score([rows[t] for t in times], "typical")["loss3"] for day, times in dates.items()
    }
    worst = max(daily, key=daily.get)
    check(expected, {"date": worst, "n": len(dates[worst]), "loss3": daily[worst]}, "Worst day")
    print(f"Largest daily Typical 3× loss • {worst} • {daily[worst]}")
    hourly = {t: losses(rows[t]["actual"], rows[t]["typical"])[1] for t in dates[worst]}
    largest = max(hourly, key=hourly.get)
    print(f"  Largest contribution at {largest:%H:%M} • {rows[largest]['actual']} actual "
          f"vs {rows[largest]['typical']} Typical • {hourly[largest]} loss")
    # Observed weather is used only here, after scoring, for descriptive context.
    for offset in (0, 1, 7):
        day = datetime.fromisoformat(worst) - timedelta(days=offset)
        observed = [v for t, v in source.items() if t.date() == day.date()]
        rentals = sum(int(v["cnt"]) for v in observed)
        wet = sum(int(v["weathersit"]) >= 3 for v in observed)
        print(f"  {day.date()} • {rentals} rentals • {wet}/{len(observed)} hours with weather code ≥3")


def main():
    check(losses(100, 80), (20, 60), "Shortfall")
    check(losses(100, 120), (20, 20), "Overestimate")
    # Higher predictions can still lose under 3×, even when the lower one misses demand.
    check(losses(100, 95)[1] < losses(100, 116)[1], True, "Counterexample")
    source = read_source(ROOT / "data/hour.csv")
    summary = json.loads((ROOT / "results/summary.json").read_text(), parse_float=Decimal)
    fallback = median(int(r["cnt"]) for t, r in source.items() if t < TRAIN_END)
    check(summary["training_median"], fallback, "Training median")
    rows = verify_rows(ROOT / "results/hourly.csv", source, fallback)
    holidays = sorted({
        v["dteday"] for t, v in source.items() if START <= t < STOP and v["holiday"] == "1"
    })
    check(summary["holidays"], holidays, "Held-out holiday dates")
    hours = (STOP - min(source)) // timedelta(hours=1)
    test_hours = (STOP - START) // timedelta(hours=1)
    audit = {
        "rows": len(source), "hours": hours, "gaps": hours - len(source),
        "duplicate_keys": 0, "null_cells": 0, "unknown_counts": hours - len(source),
        "test_gaps": test_hours - len(rows), "test_hours": test_hours,
    }
    for key, value in audit.items():
        check(summary["audit"][key], value, key)
    print(f"Source • {len(source)} readings • {audit['gaps']} gaps • training median {fallback}")
    crossings = sum(r["higher"] < r["typical"] for r in rows.values())
    print(f"75th percentile below median • {crossings}/{len(rows)} observed hours")
    for name, limit in [("overall", STOP), ("week", START + timedelta(days=5))]:
        sample = {t: r for t, r in rows.items() if t < limit}
        peak = [
            r for t, r in sample.items()
            if 7 <= t.hour <= 9 and t.weekday() < 5 and source[t]["workingday"] == "1"
        ]
        verify_scope(name, list(sample.values()), summary)
        verify_scope("peak" if name == "overall" else "week_peak", peak, summary)
    verify_worst_day(rows, source, summary["worst_day"])
    for stamp in [START + timedelta(hours=8), START + timedelta(hours=32)]:
        row = rows[stamp]
        print(f"{stamp} • UCI instant {source[stamp]['instant']} • actual {row['actual']}")
        for key in MODELS:
            one, three = losses(row["actual"], row[key])
            print(f"  {key:8s} {row[key]} • 1× {one} • 3× {three}")


if __name__ == "__main__":
    main()
