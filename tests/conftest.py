"""Synthetic fixtures.

No test in this suite reads the Kaggle dataset. Everything is built here, so the
suite runs on a clean clone, in CI, and in a couple of seconds.
"""

from __future__ import annotations

import pandas as pd
import pytest

DAY = pd.Timestamp("2016-04-12")


def minutes(n: int, start: pd.Timestamp = DAY) -> pd.DatetimeIndex:
    """`n` consecutive minutes starting at `start`."""
    return pd.date_range(start, periods=n, freq="min")


@pytest.fixture
def mets_frame():
    """Factory for a minute-level METs frame with the given METs values."""

    def _make(values, user_id=1, start=DAY):
        return pd.DataFrame(
            {
                "Id": [user_id] * len(values),
                "ActivityMinute": minutes(len(values), start),
                "mets": values,
            }
        )

    return _make


@pytest.fixture
def intensities_frame():
    """Factory for a minute-level raw Intensities frame."""

    def _make(n, user_id=1, start=DAY, value=0):
        return pd.DataFrame(
            {
                "Id": [user_id] * n,
                "ActivityMinute": minutes(n, start),
                "Intensity": [value] * n,
            }
        )

    return _make


@pytest.fixture
def empty_sleep():
    """A sleep frame with no rows: nothing is protected from the non-wear rule."""
    return pd.DataFrame(
        {"Id": pd.Series(dtype="int64"), "ActivityMinute": pd.Series(dtype="datetime64[ns]")}
    )


@pytest.fixture
def calories_frame():
    """Factory for a minute-level Calories frame with a constant per-minute value."""

    def _make(n, per_minute, user_id=1, start=DAY):
        return pd.DataFrame(
            {
                "Id": [user_id] * n,
                "ActivityMinute": minutes(n, start),
                "Calories": [per_minute] * n,
            }
        )

    return _make


@pytest.fixture
def daily_frames():
    """Two days of daily tables where the user logged sleep on the first day only."""
    days = pd.to_datetime(["2016-04-12", "2016-04-13"])
    calories = pd.DataFrame(
        {"Id": [1, 1], "ActivityDay": days, "Calories": [2000.0, 2100.0]}
    )
    steps = pd.DataFrame({"Id": [1, 1], "ActivityDay": days, "Steps": [8000, 9000]})
    sleep = pd.DataFrame(
        {
            "Id": [1],
            "ActivityDay": [days[0]],
            "TotalMinutesAsleep": [420],
            "HalfDream": [10],
            "MinutesInBed": [30],
            "SleepsInstances": [1],
        }
    )
    return calories, steps, sleep
