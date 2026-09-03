"""Correcting and aggregating minute-level data.

Nothing here reads a file. Every function takes DataFrames and returns
DataFrames, which is what makes the whole pipeline testable without the Kaggle
dataset: see ``tests/test_transform.py``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import INTENSITY_MIN_METS, NON_WEAR_MIN_MINUTES, RESTING_METS

# --------------------------------------------------------------------------
# Intensity correction
# --------------------------------------------------------------------------


def set_intensity_ranges(
    mets_df: pd.DataFrame, thresholds: list[int] | None = None
) -> pd.DataFrame:
    """Classify each minute from its METs value.

    Args:
        mets_df (pd.DataFrame): Minute-level data with a 'mets' column.
        thresholds (list[int]): Minimum METs per level, descending.
            Defaults to :data:`~fitbit_etl.config.INTENSITY_MIN_METS`.

    Returns:
        pd.DataFrame: The same frame with an 'intensity_classified' column added.
    """
    if thresholds is None:
        thresholds = INTENSITY_MIN_METS

    mets_limits = sorted(thresholds, reverse=True)
    conditions = [mets_df["mets"] >= limit for limit in mets_limits]

    # Values (3, 2, 1) matching the descending conditions; default 0 is sedentary
    values = np.arange(1, len(mets_limits) + 1)[::-1]

    mets_df["intensity_classified"] = np.select(conditions, values, default=0)

    return mets_df


def correct_intensities(
    df_intensities: pd.DataFrame, df_mets: pd.DataFrame
) -> pd.DataFrame:
    """Replace the raw Intensity values with the ones derived from METs.

    The join this depends on is validated first. Without those two checks a
    duplicated key raises an opaque ``InvalidIndexError`` and an unmatched minute
    produces a null intensity that only blows up 200 lines later, inside the
    aggregation, as ``boolean value of NA is ambiguous``.

    Args:
        df_intensities (pd.DataFrame): Minute-level raw intensities.
        df_mets (pd.DataFrame): Minute-level METs carrying 'intensity_classified'.

    Returns:
        pd.DataFrame: Intensities with the corrected 'Intensity' column.

    Raises:
        ValueError: If METs has duplicate (Id, ActivityMinute) keys, or if some
            minute in the intensities frame has no matching METs row.
    """
    duplicates = df_mets.duplicated(["Id", "ActivityMinute"]).sum()
    if duplicates:
        raise ValueError(
            f"{duplicates} duplicated (Id, ActivityMinute) keys in the METs data: "
            "the intensity mapping would be ambiguous."
        )

    mets = df_mets.set_index(["Id", "ActivityMinute"])["intensity_classified"]
    intensities = df_intensities.set_index(["Id", "ActivityMinute"])

    intensities["Intensity"] = intensities.index.map(mets)

    orphans = int(intensities["Intensity"].isna().sum())
    if orphans:
        raise ValueError(
            f"{orphans} minutes in the intensities data have no matching METs row. "
            "Check that both files cover the same date range."
        )

    intensities = intensities.reset_index()
    intensities["Intensity"] = intensities["Intensity"].astype("Int64")

    return intensities


# --------------------------------------------------------------------------
# Wear-time detection
# --------------------------------------------------------------------------


def set_wear_time(
    mets_df: pd.DataFrame,
    sleep_df: pd.DataFrame,
    min_non_wear: int = NON_WEAR_MIN_MINUTES,
    resting_mets: int = RESTING_METS,
) -> pd.DataFrame:
    """Flag every minute as worn or not worn.

    The minute files cover all 1440 minutes of a day whether or not the device
    was on the wrist, so 'sedentary' and 'not wearing it' are indistinguishable
    without this step. The rule is the actigraphy convention (Troiano et al.,
    2008): a run of at least `min_non_wear` consecutive minutes with no movement
    at all is non-wear. Minutes covered by a sleep log are exempt, because
    sleeping with the device on is wear, not non-wear.

    Args:
        mets_df (pd.DataFrame): Minute-level METs data, column 'mets'.
        sleep_df (pd.DataFrame): Minute-level sleep data, used to protect sleep.
        min_non_wear (int): Minimum run length in minutes to call it non-wear.
        resting_mets (int): METs value meaning complete rest.

    Returns:
        pd.DataFrame: The same data, sorted, with a boolean 'is_wear' column.
    """
    wear = mets_df.sort_values(["Id", "ActivityMinute"]).reset_index(drop=True)

    at_rest = (wear["mets"] == resting_mets).to_numpy()
    new_user = wear["Id"].ne(wear["Id"].shift()).to_numpy()

    # A run breaks when the rest/movement state flips or when the user changes
    flips = np.r_[True, at_rest[1:] != at_rest[:-1]]
    run_id = (flips | new_user).cumsum()
    run_len = pd.Series(run_id).groupby(run_id).transform("size").to_numpy()

    long_rest = at_rest & (run_len >= min_non_wear)

    # Protect logged sleep: it is rest, but the device was being worn
    asleep = pd.MultiIndex.from_frame(sleep_df[["Id", "ActivityMinute"]])
    minutes = pd.MultiIndex.from_frame(wear[["Id", "ActivityMinute"]])
    is_asleep = minutes.isin(asleep)

    wear["is_wear"] = ~(long_rest & ~is_asleep)

    return wear


# --------------------------------------------------------------------------
# Aggregation
# --------------------------------------------------------------------------


def transform_from_minutes(
    df: pd.DataFrame,
    func,
    format_column: str = "",
    date_format: str = "h",
    round_output: bool = False,
) -> pd.DataFrame:
    """Aggregate minute-level data to hourly or daily, through a single path.

    The aggregation strategy arrives as a parameter, so the five data families
    and the two time levels share one implementation instead of ten copies.

    Args:
        df (pd.DataFrame): Minute-level data with an 'ActivityMinute' column.
        func (callable): Aggregation function, e.g. :func:`time_calories`.
        format_column (str): Name of the main numeric column, if any.
        date_format (str): ``'h'`` for hours, ``'d'`` for days.
        round_output (bool): Round the main column to a nullable integer. Off by
            default: hourly and daily tables are built independently from the
            same minutes, so rounding each separately would make the sum of 24
            hours differ from the daily total. Keep the decimals and let the
            consumer round once, at the end.

    Returns:
        pd.DataFrame: Aggregated data, keyed by 'ActivityHour' or 'ActivityDay'.
    """
    activity = df.copy()

    activity["ActivityHour"] = activity["ActivityMinute"].dt.floor(date_format)

    activity = func(activity, format_column)

    if date_format == "d":
        activity = activity.rename(columns={"ActivityHour": "ActivityDay"})

    if format_column != "" and round_output:
        activity[format_column] = activity[format_column].round(0).astype("Int64")

    return activity


def time_calories(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Sum calories per user and time bucket, counting the minutes involved."""
    return (
        df.groupby(["Id", "ActivityHour"])
        .agg(
            Calories=(principal_column, "sum"),
            minutes_instances=(principal_column, "count"),
        )
        .reset_index()
    )


def time_intensities(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Count minutes in each intensity level per user and time bucket."""
    intensities_df = df.copy()

    # One binary column per level, from the corrected Intensity value
    intensities_df["Sedentary"] = np.where(intensities_df[principal_column] == 0, 1, 0)
    intensities_df["LightActive"] = np.where(intensities_df[principal_column] == 1, 1, 0)
    intensities_df["ModeratelyActive"] = np.where(
        intensities_df[principal_column] == 2, 1, 0
    )
    intensities_df["VeryActive"] = np.where(intensities_df[principal_column] == 3, 1, 0)

    return (
        intensities_df.groupby(["Id", "ActivityHour"])
        .agg(
            Intensity=(principal_column, "sum"),
            AverageIntensity=(principal_column, "mean"),
            SedentaryMinutes=("Sedentary", "sum"),
            LightActiveMinutes=("LightActive", "sum"),
            ModeratelyActiveMinutes=("ModeratelyActive", "sum"),
            VeryActiveMinutes=("VeryActive", "sum"),
            intensity_minutes=("Intensity", "count"),
        )
        .reset_index()
    )


def time_mets(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Sum and average METs per user and time bucket."""
    return (
        df.groupby(["Id", "ActivityHour"])
        .agg(
            mets=(principal_column, "sum"),
            mets_mean=(principal_column, "mean"),
        )
        .reset_index()
    )


def time_steps(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Sum steps per user and time bucket."""
    return (
        df.groupby(["Id", "ActivityHour"])
        .agg(Steps=(principal_column, "sum"))
        .reset_index()
    )


def time_sleep(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Sum minutes in each sleep state per user and time bucket.

    `principal_column` is unused, kept for consistency with the parent signature.
    """
    return (
        df.groupby(["Id", "ActivityHour"])
        .agg(
            TotalMinutesAsleep=("TotalMinutesAsleep", "sum"),
            HalfDream=("HalfDream", "sum"),
            MinutesInBed=("MinutesInBed", "sum"),
            SleepsInstances=("sleep_logId", "nunique"),
        )
        .reset_index()
    )


def time_wear(df: pd.DataFrame, principal_column: str) -> pd.DataFrame:
    """Count worn and not-worn minutes per user and time bucket.

    `principal_column` is unused, kept for consistency with the parent signature.
    """
    wear_df = df.copy()
    wear_df["wear"] = np.where(wear_df["is_wear"], 1, 0)
    wear_df["non_wear"] = np.where(wear_df["is_wear"], 0, 1)

    return (
        wear_df.groupby(["Id", "ActivityHour"])
        .agg(
            wear_minutes=("wear", "sum"),
            non_wear_minutes=("non_wear", "sum"),
        )
        .reset_index()
    )
