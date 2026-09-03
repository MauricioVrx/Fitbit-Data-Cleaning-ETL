"""Writing the generated CSVs.

Both functions fail loudly. A pipeline that runs unattended and prints
"could not create the file" without saying why is worse than one that stops.
"""

from __future__ import annotations

import os

import pandas as pd

from .config import export_dir

#: Sleep magnitudes that must stay null when there is no sleep log. Only the
#: event counter is filled with zero.
SLEEP_MAGNITUDES = ["TotalMinutesAsleep", "HalfDream", "MinutesInBed"]


def export_df_to_csv(
    df_min: pd.DataFrame,
    df_hr: pd.DataFrame | None = None,
    df_day: pd.DataFrame | None = None,
    date_range: str = "",
    filename: str = "",
    export_root: str | None = None,
) -> str:
    """Write the minute, hourly and daily tables of one data family.

    Args:
        df_min (pd.DataFrame): Minute-level table.
        df_hr (pd.DataFrame): Hourly table, optional.
        df_day (pd.DataFrame): Daily table, optional.
        date_range (str): Date range, used for the folder name.
        filename (str): Data family name, e.g. ``'Calories'``.
        export_root (str): Overrides the configured export root, for tests.

    Returns:
        str: The directory the files were written to.

    Raises:
        ValueError: If `date_range` or `filename` is empty.
    """
    if not filename or not date_range:
        raise ValueError(
            "export_df_to_csv needs both 'date_range' and 'filename' to build the path."
        )

    file_dir = export_dir(date_range, export_root)
    os.makedirs(file_dir, exist_ok=True)

    df_min.to_csv(f"{file_dir}/minute{filename}.csv", index=False)
    print(f"Exported: {file_dir}/minute{filename}.csv")

    if df_hr is not None:
        df_hr.to_csv(f"{file_dir}/hourly{filename}.csv", index=False)
        print(f"Exported: {file_dir}/hourly{filename}.csv")

    if df_day is not None:
        df_day.to_csv(f"{file_dir}/daily{filename}.csv", index=False)
        print(f"Exported: {file_dir}/daily{filename}.csv")

    return file_dir


def build_daily_activity(
    date_range: str,
    *dataframes: pd.DataFrame,
    export_root: str | None = None,
    **merge_parameters,
) -> pd.DataFrame:
    """Merge the daily tables into the single file the Analyze phase consumes.

    Args:
        date_range (str): Date range, used for the folder name.
        *dataframes (pd.DataFrame): Daily tables to merge, left to right.
        export_root (str): Overrides the configured export root, for tests.
        **merge_parameters: Passed straight to :func:`pandas.merge`.

    Returns:
        pd.DataFrame: The merged daily table that was written to disk.

    Raises:
        ValueError: If no DataFrame is given.
    """
    if not dataframes:
        raise ValueError("build_daily_activity needs at least one DataFrame to merge.")

    file_dir = export_dir(date_range, export_root)
    os.makedirs(file_dir, exist_ok=True)

    df_base = dataframes[0]
    for df_next in dataframes[1:]:
        df_base = pd.merge(df_base, df_next, **merge_parameters)

    # A day with no sleep log is NOT a day with zero minutes of sleep. Only the
    # event counter is filled with 0 (no sessions really did happen); the sleep
    # magnitudes stay null so mean(), corr() and sum() skip them instead of
    # being dragged down by phantom zeros.
    if "SleepsInstances" in df_base.columns:
        df_base["SleepsInstances"] = (
            df_base["SleepsInstances"].fillna(0).astype("Int64")
        )

    df_base.to_csv(f"{file_dir}/dailyActivity.csv", index=False)
    print(f"Exported: {file_dir}/dailyActivity.csv")

    return df_base
