"""Tests for the invariant checker.

A checker that never fires is worthless, and one that fires on healthy data is
worse: it trains you to ignore it. Both directions are tested here.
"""

from __future__ import annotations

import pandas as pd
import pytest

from fitbit_etl.validation import check_invariants, user_activity_range_info

DAY = pd.Timestamp("2016-04-12")
HOURS = pd.date_range(DAY, periods=24, freq="h")


def _sound_inputs():
    """A minimal but internally consistent set of pipeline outputs."""
    hourly_intensities = pd.DataFrame(
        {
            "Id": [1] * 24,
            "ActivityHour": HOURS,
            "SedentaryMinutes": [30] * 24,
            "LightActiveMinutes": [20] * 24,
            "ModeratelyActiveMinutes": [7] * 24,
            "VeryActiveMinutes": [3] * 24,
            # nullable on purpose: this is the dtype the real pipeline produces
            "intensity_minutes": pd.array([60] * 24, dtype="Int64"),
        }
    )
    minute_intensities = pd.DataFrame(
        {"Intensity": pd.array([1, 2, 3], dtype="Int64")}
    )
    minute_mets = pd.DataFrame(
        {"Id": [1, 1, 1], "ActivityMinute": pd.date_range(DAY, periods=3, freq="min")}
    )
    hourly_calories = pd.DataFrame(
        {"Id": [1] * 24, "ActivityHour": HOURS, "Calories": [80.5] * 24}
    )
    daily_calories = pd.DataFrame(
        {"Id": [1], "ActivityDay": [DAY], "Calories": [80.5 * 24]}
    )
    daily_wear = pd.DataFrame(
        {"Id": [1], "ActivityDay": [DAY], "wear_minutes": [900], "non_wear_minutes": [540]}
    )
    return {
        "hourly_intensities": hourly_intensities,
        "minute_intensities": minute_intensities,
        "minute_mets": minute_mets,
        "daily_calories": daily_calories,
        "hourly_calories": hourly_calories,
        "daily_wear": daily_wear,
    }


def test_sound_data_passes():
    """Regression: the bucket check used Series.equals(), which compares dtypes,
    so it failed on healthy data purely because int64 != Int64."""
    check_invariants(**_sound_inputs())  # must not raise


def test_unclassified_minute_is_caught():
    data = _sound_inputs()
    data["hourly_intensities"].loc[0, "SedentaryMinutes"] = 29  # one minute vanishes

    with pytest.raises(AssertionError, match="do not add up"):
        check_invariants(**data)


def test_orphan_minute_is_caught():
    data = _sound_inputs()
    data["minute_intensities"] = pd.DataFrame(
        {"Intensity": pd.array([1, None, 3], dtype="Int64")}
    )

    with pytest.raises(AssertionError, match="no matching METs row"):
        check_invariants(**data)


def test_duplicate_mets_key_is_caught():
    data = _sound_inputs()
    data["minute_mets"] = pd.DataFrame(
        {"Id": [1, 1], "ActivityMinute": [DAY, DAY]}
    )

    with pytest.raises(AssertionError, match="Duplicated"):
        check_invariants(**data)


def test_hourly_daily_mismatch_is_caught():
    """The rounding regression, guarded at pipeline level rather than unit level."""
    data = _sound_inputs()
    data["daily_calories"].loc[0, "Calories"] = 1932.5  # off by one from the hours

    with pytest.raises(AssertionError, match="sum\\(24 hours\\)"):
        check_invariants(**data)


def test_implausible_calories_are_caught():
    data = _sound_inputs()
    data["daily_calories"].loc[0, "Calories"] = 99999.0
    data["hourly_calories"]["Calories"] = 99999.0 / 24

    with pytest.raises(AssertionError, match="physiologically plausible"):
        check_invariants(**data)


# --------------------------------------------------------------------------
# user_activity_range_info
# --------------------------------------------------------------------------


def test_range_info_summarises_each_user():
    """Regression: the parameter was called `sum`, shadowing the builtin, and the
    docstring documented a `sum_col` that did not exist."""
    df = pd.DataFrame(
        {
            "Id": [1, 1, 2],
            "ActivityMinute": pd.date_range(DAY, periods=3, freq="min"),
            "Calories": [1.0, 2.0, 5.0],
        }
    )

    result = user_activity_range_info(df, "Calories")

    assert list(result["Id"]) == [1, 2]
    assert list(result["cantidad_registros"]) == [2, 1]
    assert list(result["suma_registros"]) == [3.0, 5.0]
