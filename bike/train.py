"""Run the fixed temporal experiment with python -m bike.train."""

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from .data import ROOT, START, VALID, TEST, END, WEEK_END, calendarize, read_source
from .features import design_matrix, features
from .metrics import loss, score, worst_day

OUT = ROOT / "results"
FIXED = {
    "loss": "quantile",
    "random_state": 73,
    "max_iter": 180,
    "learning_rate": 0.06,
    "min_samples_leaf": 20,
    "early_stopping": False,  # avoid a random holdout
}
RATIOS = {"typical": 1, "higher": 3}


@dataclass(frozen=True)
class Forecaster:
    relative: bool
    tree: HistGradientBoostingRegressor

    def predict(self, inputs, dates):
        x, scale = design_matrix(inputs, self.relative)
        raw = self.tree.predict(x.loc[dates]) * scale.loc[dates]
        return raw.clip(lower=0).round(2)


def select(history, holidays):
    """See only training + validation rows. Keep the winning training-only fit."""
    if history.index.max() >= pd.Timestamp(TEST):
        raise ValueError("Test counts may not enter model selection")
    fit = history.dropna().loc[lambda s: s.index < VALID]
    valid = history.dropna().loc[VALID:]
    inputs = features(history, holidays)
    design = {
        "splits_exclusive_end": {"train": [START, VALID], "validation": [VALID, TEST], "test": [TEST, END]},
        "estimator": "HistGradientBoostingRegressor",
        "fixed": FIXED,
        "features": design_matrix(inputs, False)[0].columns.tolist(),
        "n_train": len(fit),
        "n_validation": len(valid),
        "selection": {},
    }
    models = {}
    for name, ratio in RATIOS.items():
        quantile = ratio / (1 + ratio)
        candidates = []
        for relative in (False, True):
            x, scale = design_matrix(inputs, relative)
            for leaves in (15, 31):
                model = HistGradientBoostingRegressor(
                    quantile=quantile, max_leaf_nodes=leaves, **FIXED
                ).fit(x.loc[fit.index], fit / scale.loc[fit.index])
                fitted = Forecaster(relative, model)
                p = fitted.predict(inputs, valid.index)
                total = round(float(loss(valid, p, ratio).sum()), 2)
                spec = {"relative": relative, "max_leaf_nodes": leaves, "validation_loss": total}
                candidates.append((spec, fitted))
        winner, models[name] = min(candidates, key=lambda pair: pair[0]["validation_loss"])
        design["selection"][name] = {
            "quantile": quantile, "ratio": ratio, "selected": winner,
            "candidates": [spec for spec, _ in candidates],
        }
    return models, float(fit.median()), design


def predict(inputs, dates, models, median):
    """The model is fixed. Each input row can use all completed prior hours."""
    weekly = inputs[1].lag_168.loc[dates]
    return pd.DataFrame({
        **{name: model.predict(inputs, dates) for name, model in models.items()},
        "weekly": weekly.fillna(median),
        "fallback": weekly.isna().astype(int),
    })


def check_causality(y, holidays, models, median, cutoff):
    """Changing counts at and after cutoff must spare the cutoff forecast too."""
    revised = y.copy()
    revised.loc[cutoff:] = revised.loc[cutoff:].fillna(0) + 12345
    original = features(y, holidays)
    changed = features(revised, holidays)
    for part, other in zip(original, changed):
        if not part.loc[:cutoff].equals(other.loc[:cutoff]):
            raise AssertionError("Future observations changed earlier features")
    dates = y.loc[:cutoff].index
    before = predict(original, dates, models, median)
    after = predict(changed, dates, models, median)
    pd.testing.assert_frame_equal(before, after, check_exact=True)


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main():
    y, holidays, audit = calendarize(read_source())
    OUT.mkdir(exist_ok=True)
    models, median, design = select(y[y.index < TEST], holidays[holidays < TEST])
    # Persist the final choices before generating or scoring any test forecasts.
    write_json("design.json", design)
    print("Frozen validation choices", design["selection"], flush=True)
    cutoff = "2012-11-15 08:00"
    check_causality(y, holidays, models, median, cutoff)
    inputs = features(y, holidays)
    test = y.loc[TEST:]
    frame = predict(inputs, test.index, models, median)
    frame.insert(0, "actual", test)
    if not np.isfinite(frame.drop(columns="actual")).all().all():
        raise ValueError("Incomplete forecasts")
    frame["actual"] = frame.actual.astype("Int64")
    frame["weekly"] = frame.weekly.astype("Int64") if median.is_integer() else frame.weekly
    frame.to_csv(OUT / "hourly.csv", date_format="%Y-%m-%dT%H:%M", float_format="%.2f", lineterminator="\n")
    week = frame.index < WEEK_END
    peak = inputs[0].loc[test.index, "working"].eq(1) & frame.index.hour.isin([7, 8, 9])
    summary = {
        "audit": audit,
        "training_median": median,
        "holidays": holidays[holidays >= TEST].strftime("%Y-%m-%d").tolist(),
        "causality_checked_through": cutoff,
        "overall": score(frame),
        "peak": score(frame[peak]),
        "week": score(frame[week]),
        "week_peak": score(frame[week & peak]),
        "worst_day": worst_day(frame),
    }
    write_json("summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
