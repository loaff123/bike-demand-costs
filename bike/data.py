"""Verified source data and the local wall-clock calendar used by UCI."""

import hashlib
import io
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
CSV_SHA256 = "e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f"
START = "2011-01-01"
VALID = "2012-07-01"
TEST = "2012-10-01"
END = "2013-01-01"  # exclusive
WEEK_END = "2012-10-06"


def read_source(path: Path = ROOT / "data/hour.csv") -> pd.DataFrame:
    """Read the pinned UCI file, caching the single archive member locally."""
    if path.exists():
        content = path.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            with ZipFile(io.BytesIO(response.read())) as archive:
                content = archive.read("hour.csv")
    if hashlib.sha256(content).hexdigest() != CSV_SHA256:
        raise ValueError("Unexpected hour.csv checksum. Review the source before retraining.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return pd.read_csv(io.BytesIO(content))


def calendarize(raw: pd.DataFrame, start=START, end=END):
    """Make absent hours explicit. Calendar labels are known before each day."""
    days = pd.to_datetime(raw.dteday, format="%Y-%m-%d")
    if days.isna().any() or not raw.hr.isin(range(24)).all():
        raise ValueError("Invalid date or hour")
    key = pd.DatetimeIndex(days + pd.to_timedelta(raw.hr, unit="h"))
    duplicates = int(key.duplicated().sum())
    if duplicates:
        raise ValueError(f"Found {duplicates} duplicate hourly keys")
    hours = pd.date_range(start, end, freq="h", inclusive="left", name="timestamp")
    if len(key.difference(hours)):
        raise ValueError("Hour outside expected coverage")
    if not raw.holiday.dropna().isin([0, 1]).all():
        raise ValueError("Invalid holiday code")
    flags = raw.holiday.groupby(days)
    if (flags.nunique() > 1).any():
        raise ValueError("Conflicting holiday codes for a single date")
    # Use only the known holiday flag to identify the schedule. No count or
    # weather values are filled, including at daylight-saving transitions.
    holidays = flags.first().reindex(hours.normalize().unique())
    if holidays.isna().any():
        raise ValueError("Calendar needs a known holiday flag for every date")
    y = pd.Series(raw.cnt.to_numpy(dtype=float), index=key, name="actual").reindex(hours)
    audit = {
        "rows": len(raw),
        "hours": len(hours),
        "gaps": len(hours) - len(raw),
        "duplicate_keys": duplicates,
        "null_cells": int(raw.isna().sum().sum()),
        "unknown_counts": int(y.isna().sum()),
        "test_gaps": int(y.loc[TEST:].isna().sum()),
        "test_hours": len(y.loc[TEST:]),
    }
    return y, holidays[holidays.eq(1)].index, audit
