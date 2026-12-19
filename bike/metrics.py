"""Score a common set of observed hours across all three predictors."""

import numpy as np

MODELS = ("typical", "higher", "weekly")


def loss(y, prediction, ratio):
    if ratio not in (1, 3):
        raise ValueError("Allowed ratios are 1 and 3")
    error = y - prediction
    return ratio * np.maximum(error, 0) + np.maximum(-error, 0)


def score(frame):
    # Only actuals can be missing in the released CSV. For slices and external
    # inputs, require all forecasts to be present too.
    rows = frame.dropna(subset=["actual", *MODELS])
    results = {"n": len(rows), "fallback": int(rows.fallback.sum())}
    for name in MODELS:
        # Use integer hundredths so totals exactly match the published CSV.
        y = (100 * rows.actual).round().astype("int64")
        p = (100 * rows[name]).round().astype("int64")
        total = int(loss(y, p, 1).sum()) / 100
        results[name] = {
            "mae": round(total / len(rows), 4) if len(rows) else None,
            "loss1": total,
            "loss3": int(loss(y, p, 3).sum()) / 100,
            "under": int((p < y).sum()),
            "over": int((p > y).sum()),
            "exact": int((p == y).sum()),
        }
    return results


def worst_day(frame):
    """Largest total Typical loss at 3×, with the earliest date breaking ties."""
    valid = frame.dropna(subset=["actual", *MODELS])
    costs = loss(valid.actual, valid.typical, 3).groupby(valid.index.date)
    if valid.empty:
        return None
    totals = costs.sum().round(2)
    day = totals.idxmax()
    return {"date": day.isoformat(), "n": int(costs.size()[day]), "loss3": float(totals[day])}
