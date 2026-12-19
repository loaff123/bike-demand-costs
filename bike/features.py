"""Everything visible at the start of a local hour."""

import pandas as pd


def at_lag(y: pd.Series, hours: int) -> pd.Series:
    """Look up a clock time even when the input skips observations."""
    if hours < 1:
        raise ValueError("Lags must precede the prediction")
    return y.shift(freq=pd.Timedelta(hours=hours)).reindex(y.index)


def features(y: pd.Series, holidays: pd.DatetimeIndex):
    """Return calendar and past counts, plus a causal local level estimate."""
    t = y.index
    if not t.equals(pd.date_range(t[0], t[-1], freq="h")):
        raise ValueError("Calendarize first so every wall-clock slot is represented")
    holiday = t.normalize().isin(holidays)
    working = (t.dayofweek < 5) & ~holiday
    cal = pd.DataFrame(
        {
            "month": t.month,
            "weekday": t.dayofweek,
            "hour": t.hour,
            "holiday": holiday.astype(int),
            "working": working.astype(int),
            "hour_by_day_type": t.hour + 24 * working,
        },
        index=t,
    )
    lags = {f"lag_{h}": at_lag(y, h) for h in (1, 2, 3, 24, 48, 168, 336)}
    past = lags["lag_1"]
    for window in (6, 24, 168):
        lags[f"mean_{window}"] = past.rolling(window, min_periods=1).mean()
    # Local scale for a validation candidate. At cold start 100 is a fixed
    # unit, so no fitted value or subsequent count enters an early row.
    level = past.rolling(336, min_periods=24).mean().clip(lower=1).fillna(100)
    return cal, pd.DataFrame(lags), level


def design_matrix(inputs, relative: bool):
    """Use raw rentals or rentals in units of the prior fortnight's mean."""
    calendar, counts, level = inputs
    scale = level if relative else pd.Series(1.0, index=calendar.index)
    return pd.concat([calendar, counts.div(scale, axis=0)], axis=1), scale
