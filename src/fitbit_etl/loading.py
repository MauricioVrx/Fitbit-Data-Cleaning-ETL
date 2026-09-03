"""Reading the raw Fitbit exports.

Everything here touches the filesystem. The transformations live in
:mod:`fitbit_etl.transform`, which works on DataFrames and needs no files, so it
can be tested without the dataset.
"""

from __future__ import annotations

import pandas as pd

from .config import FITBIT_DATETIME_FORMAT


def read_minute_file(
    url: str,
    file_name: str,
    time_name: str = "ActivityMinute",
    ext_file: str = "Narrow",
) -> pd.DataFrame:
    """Read one minute-level CSV and normalise its timestamp column.

    Args:
        url (str): Directory holding the file.
        file_name (str): Keyword in the file name, e.g. ``'Intensities'``.
        time_name (str): Name of the datetime column in that file.
        ext_file (str): File-name variant. ``'Narrow'`` for most files, ``''`` for sleep.

    Returns:
        pd.DataFrame: Minute-level data with `time_name` parsed and floored to the minute.
    """
    data_activity = pd.read_csv(f"{url}/minute{file_name}{ext_file}_merged.csv")

    data_activity[time_name] = pd.to_datetime(
        data_activity[time_name], format=FITBIT_DATETIME_FORMAT
    ).dt.floor("min")

    return data_activity


def read_hour_file(url: str, file_name: str) -> pd.DataFrame:
    """Read an original hourly file, for comparison against the generated one.

    Args:
        url (str): Directory holding the file.
        file_name (str): Full file name, including the ``.csv`` extension.

    Returns:
        pd.DataFrame: Hourly data with 'ActivityHour' parsed.
    """
    original_activity = pd.read_csv(f"{url}/{file_name}")

    original_activity["ActivityHour"] = pd.to_datetime(
        original_activity["ActivityHour"], format=FITBIT_DATETIME_FORMAT
    ).dt.floor("min")

    return original_activity


def check_intensity_by_mets(url: str, moderate_cut: int = 35) -> pd.DataFrame:
    """Measure how far the raw Intensity column drifts from its own METs values.

    This is the check that justifies the whole correction: it reports the minutes
    Fitbit labels 'light' whose METs value exceeds Fitbit's *own* moderate cut.

    Args:
        url (str): Directory holding the METs and Intensities files.
        moderate_cut (int): METs value above which a minute is no longer light.

    Returns:
        pd.DataFrame: Minimum and maximum METs observed for each raw Intensity value.
    """
    mets = pd.read_csv(f"{url}/minuteMETsNarrow_merged.csv")
    intensity = pd.read_csv(f"{url}/minuteIntensitiesNarrow_merged.csv")

    dfs_merged = pd.merge(mets, intensity, on=["Id", "ActivityMinute"], how="left")

    contradictory = len(
        dfs_merged[(dfs_merged["METs"] > moderate_cut) & (dfs_merged["Intensity"] == 1)]
    )
    print(
        f"Minutes labelled Intensity 1 with METs above {moderate_cut}: {contradictory:,}"
    )

    return dfs_merged.groupby(["Intensity"]).agg(
        min_mets=("METs", "min"),
        max_mets=("METs", "max"),
    )
