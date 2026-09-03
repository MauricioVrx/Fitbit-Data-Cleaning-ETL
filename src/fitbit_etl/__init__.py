"""Fitbit Data Integrity Pipeline.

The *Process* phase of the Bellabeat case study: it rebuilds the hourly and
daily aggregations from minute-level data, reclassifies activity intensity from
METs using published cut-points instead of the manufacturer's, and separates
device wear time from genuine sedentary time.

It does not classify behaviour. That is the *Analyze* phase, and it lives in a
separate project.
"""

from __future__ import annotations

from .config import (
    DATA_ROOT,
    DATE_RANGES,
    EXPORT_ROOT,
    INTENSITY_BUCKETS,
    INTENSITY_LABELS,
    INTENSITY_MIN_METS,
    NON_WEAR_MIN_MINUTES,
    RESTING_METS,
    VALID_DAY_MIN_WEAR_MINUTES,
    base_dir,
    export_dir,
)
from .export import build_daily_activity, export_df_to_csv
from .loading import check_intensity_by_mets, read_hour_file, read_minute_file
from .pipeline import (
    calories_shortcut,
    intensities_shortcut,
    mets_shortcut,
    sleeps_shortcut,
    steps_shortcut,
    wear_shortcut,
)
from .transform import (
    correct_intensities,
    set_intensity_ranges,
    set_wear_time,
    time_calories,
    time_intensities,
    time_mets,
    time_sleep,
    time_steps,
    time_wear,
    transform_from_minutes,
)
from .validation import (
    check_invariants,
    differences_from_original,
    user_activity_range_info,
)

__version__ = "2.0.0"

__all__ = [
    # config
    "DATA_ROOT",
    "DATE_RANGES",
    "EXPORT_ROOT",
    "INTENSITY_BUCKETS",
    "INTENSITY_LABELS",
    "INTENSITY_MIN_METS",
    "NON_WEAR_MIN_MINUTES",
    "RESTING_METS",
    "VALID_DAY_MIN_WEAR_MINUTES",
    "base_dir",
    "export_dir",
    # loading
    "check_intensity_by_mets",
    "read_hour_file",
    "read_minute_file",
    # transform
    "correct_intensities",
    "set_intensity_ranges",
    "set_wear_time",
    "time_calories",
    "time_intensities",
    "time_mets",
    "time_sleep",
    "time_steps",
    "time_wear",
    "transform_from_minutes",
    # pipeline
    "calories_shortcut",
    "intensities_shortcut",
    "mets_shortcut",
    "sleeps_shortcut",
    "steps_shortcut",
    "wear_shortcut",
    # validation
    "check_invariants",
    "differences_from_original",
    "user_activity_range_info",
    # export
    "build_daily_activity",
    "export_df_to_csv",
]
