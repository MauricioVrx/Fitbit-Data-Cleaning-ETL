"""Tests for the export step.

The failure modes here are the expensive ones: writing a file and reporting
success when nothing was written, or filling an absent measurement with a zero
that a downstream average then treats as real.
"""

from __future__ import annotations

import pandas as pd
import pytest

from fitbit_etl.export import build_daily_activity, export_df_to_csv

MERGE = {"on": ["Id", "ActivityDay"], "how": "left"}


# --------------------------------------------------------------------------
# Absent sleep must not become zero
# --------------------------------------------------------------------------


def test_missing_sleep_stays_null(tmp_path, daily_frames):
    """Regression: days with no sleep log were written as 0 minutes asleep.
    It hit 52.8% of the real rows and halved the mean sleep time."""
    calories, steps, sleep = daily_frames

    result = build_daily_activity(
        "TEST", calories, steps, sleep, export_root=str(tmp_path), **MERGE
    )

    missing = result[result["ActivityDay"] == pd.Timestamp("2016-04-13")]
    assert missing["TotalMinutesAsleep"].isna().all()
    assert (missing["SleepsInstances"] == 0).all()


def test_missing_sleep_is_excluded_from_the_mean(tmp_path, daily_frames):
    """The consequence of the rule above: the average is not dragged to half."""
    calories, steps, sleep = daily_frames

    result = build_daily_activity(
        "TEST", calories, steps, sleep, export_root=str(tmp_path), **MERGE
    )

    assert result["TotalMinutesAsleep"].mean() == 420  # not 210


def test_sleep_counter_is_filled_with_zero(tmp_path, daily_frames):
    """SleepsInstances counts events, so zero events really is zero."""
    calories, steps, sleep = daily_frames

    result = build_daily_activity(
        "TEST", calories, steps, sleep, export_root=str(tmp_path), **MERGE
    )

    assert result["SleepsInstances"].notna().all()


# --------------------------------------------------------------------------
# Success and failure must be distinguishable
# --------------------------------------------------------------------------


def test_returns_the_dataframe_it_wrote(tmp_path, daily_frames):
    """Regression: the function returned None on success and on failure alike."""
    calories, steps, sleep = daily_frames

    result = build_daily_activity(
        "TEST", calories, steps, sleep, export_root=str(tmp_path), **MERGE
    )

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 2


def test_writes_the_file_where_it_says(tmp_path, daily_frames):
    calories, steps, sleep = daily_frames

    build_daily_activity(
        "TEST", calories, steps, sleep, export_root=str(tmp_path), **MERGE
    )

    written = tmp_path / "export_TEST" / "dailyActivity.csv"
    assert written.exists()
    assert len(pd.read_csv(written)) == 2


def test_no_dataframes_raises(tmp_path):
    """Regression: a bare except swallowed this and printed a generic message."""
    with pytest.raises(ValueError, match="at least one DataFrame"):
        build_daily_activity("TEST", export_root=str(tmp_path))


def test_a_broken_merge_raises_instead_of_printing(tmp_path, daily_frames):
    """Regression: the bare except turned any failure into a print and a None."""
    calories, steps, _ = daily_frames
    steps = steps.rename(columns={"ActivityDay": "WrongName"})

    with pytest.raises(KeyError):
        build_daily_activity(
            "TEST", calories, steps, export_root=str(tmp_path), **MERGE
        )


# --------------------------------------------------------------------------
# export_df_to_csv
# --------------------------------------------------------------------------


def test_export_writes_the_three_levels(tmp_path, daily_frames):
    calories, steps, _ = daily_frames

    export_df_to_csv(
        calories, steps, calories, date_range="TEST", filename="Thing",
        export_root=str(tmp_path),
    )

    folder = tmp_path / "export_TEST"
    for level in ("minute", "hourly", "daily"):
        assert (folder / f"{level}Thing.csv").exists()


def test_export_minute_only_writes_one_file(tmp_path, daily_frames):
    calories, _, _ = daily_frames

    export_df_to_csv(
        calories, date_range="TEST", filename="Thing", export_root=str(tmp_path)
    )

    folder = tmp_path / "export_TEST"
    assert (folder / "minuteThing.csv").exists()
    assert not (folder / "hourlyThing.csv").exists()


@pytest.mark.parametrize("date_range, filename", [("", "Thing"), ("TEST", "")])
def test_export_without_a_path_raises(tmp_path, daily_frames, date_range, filename):
    """Regression: it used to print a message and return, writing nothing."""
    calories, _, _ = daily_frames

    with pytest.raises(ValueError, match="date_range"):
        export_df_to_csv(
            calories, date_range=date_range, filename=filename,
            export_root=str(tmp_path),
        )
