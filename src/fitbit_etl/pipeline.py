"""The shortcuts that wire loading, correction and aggregation together.

One function per data family. Each returns the minute, hourly and daily tables,
so the notebook reads as a sequence of five identical steps.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import INTENSITY_MIN_METS
from .loading import read_minute_file
from .transform import (
    correct_intensities,
    set_intensity_ranges,
    set_wear_time,
    time_calories,
    time_intensities,
    time_sleep,
    time_steps,
    time_wear,
    transform_from_minutes,
)


def mets_shortcut(
    url: str, file_name: str = "METs", thresholds: list[int] | None = None
) -> pd.DataFrame:
    """METs: read the minutes and derive the corrected intensity class.

    Returns:
        pd.DataFrame: Minute-level METs with an 'intensity_classified' column.
    """
    if thresholds is None:
        thresholds = INTENSITY_MIN_METS

    mins_mets = read_minute_file(url, file_name)
    mins_mets = mins_mets.rename(columns={"METs": "mets"})

    return set_intensity_ranges(mins_mets, thresholds)


def intensities_shortcut(
    url: str, file_name: str, df_mins_mets: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Intensities: read, correct from METs, aggregate.

    Returns:
        tuple: Minute, hourly and daily intensity tables.
    """
    mins_intensities = read_minute_file(url, file_name)
    mins_intensities = correct_intensities(mins_intensities, df_mins_mets)

    hourly_intensities = transform_from_minutes(
        mins_intensities, time_intensities, "Intensity"
    )
    daily_intensities = transform_from_minutes(
        mins_intensities, time_intensities, "Intensity", date_format="d"
    )

    return mins_intensities, hourly_intensities, daily_intensities


def calories_shortcut(
    url: str, file_name: str = "Calories"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Calories: read and aggregate. Nothing is corrected, so it acts as control.

    Returns:
        tuple: Minute, hourly and daily calorie tables.
    """
    mins_calories = read_minute_file(url, file_name)

    hourly_calories = transform_from_minutes(mins_calories, time_calories, "Calories")
    daily_calories = transform_from_minutes(
        mins_calories, time_calories, "Calories", date_format="d"
    )

    return mins_calories, hourly_calories, daily_calories


def steps_shortcut(
    url: str, file_name: str = "Steps"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Steps: read and aggregate.

    Returns:
        tuple: Minute, hourly and daily step tables.
    """
    mins_steps = read_minute_file(url, file_name)

    hourly_steps = transform_from_minutes(mins_steps, time_steps, "Steps")
    daily_steps = transform_from_minutes(
        mins_steps, time_steps, "Steps", date_format="d"
    )

    return mins_steps, hourly_steps, daily_steps


def sleeps_shortcut(
    url: str, file_name: str = "Sleep", time_name: str = "date"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Sleep: read, derive the per-state flags, aggregate.

    The sleep file uses a different naming convention and its own column names,
    which is why it needs its own renaming step.

    Returns:
        tuple: Minute, hourly and daily sleep tables.
    """
    mins_sleep = read_minute_file(url, file_name, time_name=time_name, ext_file="")

    mins_sleep = mins_sleep.rename(
        columns={
            "date": "ActivityMinute",
            "value": "sleep_value",
            "logId": "sleep_logId",
        }
    )

    # Fitbit's sleep states: 1 asleep, 2 restless, 3 awake in bed
    mins_sleep["TotalMinutesAsleep"] = np.where(mins_sleep["sleep_value"] == 1, 1, 0)
    mins_sleep["HalfDream"] = np.where(mins_sleep["sleep_value"] == 2, 1, 0)
    mins_sleep["MinutesInBed"] = np.where(mins_sleep["sleep_value"] == 3, 1, 0)

    hourly_sleep = transform_from_minutes(mins_sleep, time_sleep)
    daily_sleep = transform_from_minutes(mins_sleep, time_sleep, date_format="d")

    return mins_sleep, hourly_sleep, daily_sleep


def wear_shortcut(
    df_mins_mets: pd.DataFrame, df_mins_sleep: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Wear time: flag non-wear and aggregate.

    Needs both METs and Sleep minutes, so it runs after those two are loaded.

    Returns:
        tuple: Minute, hourly and daily wear-time tables.
    """
    mins_wear = set_wear_time(df_mins_mets, df_mins_sleep)

    hourly_wear = transform_from_minutes(mins_wear, time_wear)
    daily_wear = transform_from_minutes(mins_wear, time_wear, date_format="d")

    return mins_wear, hourly_wear, daily_wear
