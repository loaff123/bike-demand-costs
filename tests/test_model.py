"""Deterministic, offline edge cases plus a fitted-model causality check."""

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from bike.data import calendarize, read_source, TEST
from bike.features import at_lag, features, design_matrix
from bike.metrics import loss, score, worst_day
from bike.train import check_causality, predict, select


def fixture_rows():
    hours = pd.date_range("2012-05-01", periods=30 * 24, freq="h")
    return pd.DataFrame({
        "dteday": hours.strftime("%Y-%m-%d"),
        "hr": hours.hour,
        "holiday": hours.day.isin([7, 8]).astype(int),
        "cnt": np.arange(len(hours)),
    })


def daily_grid(raw):
    return calendarize(raw, "2012-05-01", "2012-05-31")


def test_clock_lags_skip_no_missing_hour():
    raw = fixture_rows().drop(14)
    y, _, audit = daily_grid(raw)
    assert audit["gaps"] == 1
    assert pd.isna(y.iloc[14])
    # Sparse input is deliberate. The intervening gap makes a positional
    # shift point to 05:00 when yesterday's 06:00 is needed.
    sparse = y.dropna()
    assert sparse.shift(24).loc["2012-05-02 06:00"] == 5
    assert at_lag(sparse, 24).loc["2012-05-02 06:00"] == 6
    assert at_lag(sparse, 168).loc["2012-05-08 06:00"] == 6
    assert pd.isna(at_lag(sparse, 24).loc["2012-05-02 14:00"])
    assert pd.isna(at_lag(sparse, 168).loc["2012-05-08 14:00"])
    with pytest.raises(ValueError, match="Calendarize"):
        features(sparse, pd.DatetimeIndex([]))
    with pytest.raises(ValueError, match="precede"):
        at_lag(y, 0)


def test_weekly_missing_uses_training_median_and_preserves_zero():
    y, holidays, _ = daily_grid(fixture_rows().drop(1))
    inputs = features(y, holidays)
    df = predict(inputs, y.index[168:171], models={}, median=124)
    assert df.weekly.tolist() == [0, 124, 2]
    assert df.fallback.tolist() == [0, 1, 0]
    assert pd.isna(inputs[1].lag_168.iloc[169])  # native missing for boosting


def test_holiday_flags_and_missing_data():
    raw = fixture_rows().drop(152)
    raw.loc[9, "cnt"] = np.nan
    y, holidays, audit = daily_grid(raw)
    assert audit["null_cells"] == 1 and audit["unknown_counts"] == 2
    assert pd.isna(y.iloc[9])
    cal, lags, _ = features(y, holidays)
    assert cal.loc["2012-05-07":"2012-05-08", "holiday"].sum() == 48
    assert cal.loc["2012-05-07":"2012-05-08", "working"].sum() == 0
    assert cal.loc["2012-05-09", "working"].sum() == 24
    assert cal.loc["2012-05-05", "working"].sum() == 0  # Saturday
    assert lags.mean_6.iloc[10] == 6  # [4,5,6,7,8,unknown], excludes 10


def test_bad_inputs_fail_closed(tmp_path):
    raw = fixture_rows()
    with pytest.raises(ValueError, match="duplicate"):
        daily_grid(pd.concat([raw, raw.iloc[[0]]], ignore_index=True))
    raw.loc[0, "hr"] = 24
    with pytest.raises(ValueError, match="Invalid date or hour"):
        daily_grid(raw)
    source = tmp_path / "hour.csv"
    source.write_text("broken", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        read_source(source)


def test_target_components_and_weather_cannot_enter_features():
    raw = fixture_rows()
    y, holidays, _ = daily_grid(raw)
    dirty, _, _ = daily_grid(raw.assign(casual=300, registered=12, temp=30, weathersit=3))
    x, scale = design_matrix(features(y, holidays), relative=True)
    other, _ = design_matrix(features(dirty, holidays), relative=True)
    pd.testing.assert_frame_equal(x, other)
    assert scale.iloc[336] == y.iloc[:336].mean()
    assert x.iloc[336]["lag_1"] == 335 / scale.iloc[336]
    assert x.iloc[336]["mean_24"] == y.iloc[312:336].mean() / scale.iloc[336]


def test_fitted_models_respect_cutoff_and_rolling_updates():
    times = pd.date_range("2012-06-20", "2012-10-03", freq="h")
    y = pd.Series(100.0 + 13 * times.hour + times.dayofweek, index=times)
    y.loc["2012-07-01":] += 1000
    y.loc["2012-09-30 23:00"] = np.nan
    holidays = pd.DatetimeIndex([])
    with pytest.raises(ValueError, match="Test counts"):
        select(y, holidays)
    with threadpool_limits(limits=1):
        models, median, spec = select(y[y.index < TEST], holidays)
        assert median == y.loc[:"2012-06-30"].median()
        assert spec["n_train"] == 11 * 24
        assert spec["n_validation"] == 92 * 24 - 1
        assert {k: m.tree.quantile for k, m in models.items()} == {"typical": 0.5, "higher": 0.75}
        check_causality(y, holidays, models, median, "2012-10-01 08:00")
        _, counts, _ = features(y, holidays)
        assert counts.lag_1.loc["2012-10-01 09:00"] == y.loc["2012-10-01 08:00"]
        forecast = predict(features(y, holidays), times[times >= TEST], models, median)
        assert forecast.notna().all().all()


@pytest.mark.parametrize("pred,expected", [(80, (20, 60)), (120, (20, 20)), (100, (0, 0))])
def test_asymmetry(pred, expected):
    assert tuple(loss(100, pred, r) for r in [1, 3]) == expected


def test_higher_forecast_can_lose_even_at_triple_penalty():
    assert loss(100, 95, 3) < loss(100, 120, 3)


def test_common_support_and_empty_interval():
    df = pd.DataFrame({
        "actual": [100, np.nan, 110], "weekly": [80, 2, np.nan],
        "typical": [100, 2, 105], "higher": [127, 2, 109], "fallback": [0, 1, 0],
    }, index=pd.date_range("2012-10-01", periods=3, freq="h"))
    report = score(df)
    assert report["n"] == 1 and report["fallback"] == 0
    assert report["weekly"]["under"] == 1 and report["weekly"]["loss3"] == 60
    assert report["typical"]["exact"] == 1 and report["higher"]["over"] == 1
    for blank in (df.iloc[:0], df.iloc[1:]):
        empty = score(blank)
        assert empty["n"] == 0 and empty["typical"]["mae"] is None
        assert worst_day(blank) is None
