"""Tests for the correction and aggregation logic.

Each test names the property it protects. Several of them are regression tests:
they encode a bug that was found in this pipeline and fixed, so it cannot come
back silently.
"""

from __future__ import annotations

import pandas as pd
import pytest

from fitbit_etl.config import INTENSITY_BUCKETS, INTENSITY_MIN_METS
from fitbit_etl.transform import (
    correct_intensities,
    set_intensity_ranges,
    set_wear_time,
    time_calories,
    time_intensities,
    time_wear,
    transform_from_minutes,
)

# --------------------------------------------------------------------------
# Intensity thresholds
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mets, expected",
    [
        (14, 0),  # deep sedentary
        (15, 0),  # 1.5 MET is the top of sedentary, not the bottom of light
        (16, 1),  # light starts here, matching Fitbit's own boundary
        (29, 1),  # top of light
        (30, 2),  # 3.0 MET: moderate. Fitbit wrongly puts this at 3.6
        (35, 2),  # inside the band Fitbit mislabels as light
        (59, 2),  # top of moderate
        (60, 3),  # 6.0 MET: vigorous
        (157, 3),  # highest value observed in the dataset
    ],
)
def test_intensity_boundaries_follow_the_compendium(mets_frame, mets, expected):
    """Every cut-point matches Ainsworth et al. (2011), not the manufacturer."""
    result = set_intensity_ranges(mets_frame([mets]))
    assert result["intensity_classified"].iloc[0] == expected


def test_thresholds_are_the_published_ones():
    """Guards the constant itself: 3.0 MET, not Fitbit's 3.6."""
    assert INTENSITY_MIN_METS == [60, 30, 16]


# --------------------------------------------------------------------------
# The METs <-> Intensities join
# --------------------------------------------------------------------------


def test_orphan_minute_raises_a_clear_error(mets_frame, intensities_frame):
    """Regression: an unmatched minute used to blow up far away, as
    'boolean value of NA is ambiguous', inside the aggregation."""
    mets = set_intensity_ranges(mets_frame([70] * 59))
    intensities = intensities_frame(60)

    with pytest.raises(ValueError, match="no matching METs row"):
        correct_intensities(intensities, mets)


def test_duplicate_key_raises_a_clear_error(mets_frame, intensities_frame):
    """Regression: a duplicated key used to raise an opaque InvalidIndexError."""
    mets = set_intensity_ranges(mets_frame([70, 20]))
    mets["ActivityMinute"] = mets["ActivityMinute"].iloc[0]  # force a duplicate

    with pytest.raises(ValueError, match="duplicated"):
        correct_intensities(intensities_frame(1), mets)


def test_correction_overwrites_the_raw_intensity(mets_frame, intensities_frame):
    """The whole point: the METs-derived value wins over Fitbit's label."""
    mets = set_intensity_ranges(mets_frame([70] * 5))
    corrected = correct_intensities(intensities_frame(5, value=1), mets)

    assert (corrected["Intensity"] == 3).all()


# --------------------------------------------------------------------------
# Aggregation consistency
# --------------------------------------------------------------------------


def test_sum_of_hours_equals_the_day(calories_frame):
    """Regression: hourly and daily were rounded independently, so the sum of 24
    hours could differ from the daily total by a unit."""
    mins = calories_frame(120, 0.605)  # 72.6 kcal total, deliberately not round

    hourly = transform_from_minutes(mins, time_calories, "Calories")
    daily = transform_from_minutes(mins, time_calories, "Calories", date_format="d")

    assert hourly["Calories"].sum() == pytest.approx(daily["Calories"].iloc[0])
    assert daily["Calories"].iloc[0] == pytest.approx(72.6)


def test_rounding_is_opt_in(calories_frame):
    """round_output must default to off, or the invariant above breaks again."""
    mins = calories_frame(60, 0.605)

    unrounded = transform_from_minutes(mins, time_calories, "Calories")
    rounded = transform_from_minutes(
        mins, time_calories, "Calories", round_output=True
    )

    assert unrounded["Calories"].iloc[0] == pytest.approx(36.3)
    assert rounded["Calories"].iloc[0] == 36


def test_daily_aggregation_renames_the_time_column(calories_frame):
    """Daily tables key on ActivityDay; hourly ones on ActivityHour."""
    mins = calories_frame(60, 1.0)

    assert "ActivityHour" in transform_from_minutes(mins, time_calories, "Calories")
    assert "ActivityDay" in transform_from_minutes(
        mins, time_calories, "Calories", date_format="d"
    )


def test_every_minute_lands_in_exactly_one_bucket(mets_frame, intensities_frame):
    """The four intensity buckets must add up to the minutes counted."""
    mets = set_intensity_ranges(mets_frame([10, 20, 40, 80] * 15))
    corrected = correct_intensities(intensities_frame(60), mets)

    hourly = transform_from_minutes(corrected, time_intensities, "Intensity")
    row = hourly.iloc[0]

    assert row[INTENSITY_BUCKETS].sum() == row["intensity_minutes"] == 60


# --------------------------------------------------------------------------
# Wear-time detection
# --------------------------------------------------------------------------


def test_long_motionless_run_is_non_wear(mets_frame, empty_sleep):
    """60+ consecutive minutes at rest with no sleep log means the device was off."""
    result = set_wear_time(mets_frame([10] * 90), empty_sleep)

    assert not result["is_wear"].any()


def test_short_motionless_run_is_still_wear(mets_frame, empty_sleep):
    """A 59-minute run is below the threshold: sitting still is not non-wear."""
    result = set_wear_time(mets_frame([10] * 59 + [40]), empty_sleep)

    assert result["is_wear"].all()


def test_logged_sleep_counts_as_wear(mets_frame):
    """Sleeping with the device on is wear. Without this, sleep looks like non-wear."""
    mets = mets_frame([10] * 90)
    sleep = mets[["Id", "ActivityMinute"]].copy()

    result = set_wear_time(mets, sleep)

    assert result["is_wear"].all()


def test_runs_do_not_bleed_across_users(mets_frame, empty_sleep):
    """Two users with 45 motionless minutes each must not merge into one 90-run."""
    a = mets_frame([10] * 45, user_id=1)
    b = mets_frame([10] * 45, user_id=2)

    result = set_wear_time(pd.concat([a, b], ignore_index=True), empty_sleep)

    assert result["is_wear"].all()


def test_wear_and_non_wear_add_up_to_the_minutes_recorded(mets_frame, empty_sleep):
    """No minute may be lost or double counted between the two columns."""
    mets = set_wear_time(mets_frame([10] * 90 + [50] * 30), empty_sleep)

    hourly = transform_from_minutes(mets, time_wear)
    total = hourly["wear_minutes"].sum() + hourly["non_wear_minutes"].sum()

    assert total == 120
