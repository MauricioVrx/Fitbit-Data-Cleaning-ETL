"""Checking that the pipeline did what it claims.

Two kinds of check live here:

* :func:`check_invariants` -- properties that must hold on every run. It raises,
  so a broken run stops instead of quietly writing wrong CSVs.
* The comparison helpers -- they print, because their job is to let a human read
  the difference between what was generated and what the source files said.
"""

from __future__ import annotations

import pandas as pd

from .config import INTENSITY_BUCKETS


def user_activity_range_info(
    user_df: pd.DataFrame, sum_col: str, time_name: str = "ActivityMinute"
) -> pd.DataFrame:
    """Summarise each user's tracking window and volume.

    Useful for telling apart "the user was inactive" from "there is no data".

    Args:
        user_df (pd.DataFrame): Data with 'Id', a datetime column and a value column.
        sum_col (str): Name of the column to sum.
        time_name (str): Name of the datetime column.

    Returns:
        pd.DataFrame: One row per user with first/last timestamp, record count and sum.
    """
    return (
        user_df.groupby(["Id"])
        .agg(
            fecha_inicial=(time_name, "min"),
            fecha_final=(time_name, "max"),
            cantidad_registros=(time_name, "count"),
            suma_registros=(sum_col, "sum"),
        )
        .reset_index()
    )


def differences_from_original(
    new_df: pd.DataFrame, original_df: pd.DataFrame, new_col: str, org_col: str
) -> pd.DataFrame:
    """Compare a generated hourly table against the original file.

    The two success criteria are deliberately opposite. For calories nothing is
    corrected, so the difference should be about zero. For intensity the whole
    point is to reclassify, so a difference of zero would mean the correction
    never applied.

    Args:
        new_df (pd.DataFrame): Generated hourly table.
        original_df (pd.DataFrame): Original hourly file.
        new_col (str): Column holding the generated values.
        org_col (str): Column holding the original values.

    Returns:
        pd.DataFrame: The merged frame, for further inspection.
    """
    dfs_merged = pd.merge(
        original_df,
        new_df,
        on=["Id", "ActivityHour"],
        how="left",
        suffixes=("_original", "_generado"),  # never guess which side is which
    )

    span = dfs_merged["ActivityHour"]
    print(f"{span.min()}  -  {span.max()} ( {span.max() - span.min()} )")
    print(f"Cantidad de registros : {span.count()}\n")

    print("> Campos vacíos")
    print(dfs_merged[[new_col, org_col]].isnull().sum().to_string())

    # The original hourly files store whole numbers. The generated tables keep
    # their decimals on purpose, so that sum(24 hours) == daily total exactly.
    # Round a copy here to compare like with like: otherwise those decimals show
    # up as a difference that is an artefact of the comparison.
    compared = dfs_merged[[new_col, org_col]].round(0)

    print("\n> Suma de valores")
    print(compared.sum().astype("int64").to_string())

    difference = int(abs(compared[new_col].sum() - compared[org_col].sum()))
    print(f"\n> Diferencia de valores : {difference}\n")

    return dfs_merged


def check_invariants(
    hourly_intensities: pd.DataFrame,
    minute_intensities: pd.DataFrame,
    minute_mets: pd.DataFrame,
    daily_calories: pd.DataFrame,
    hourly_calories: pd.DataFrame,
    daily_wear: pd.DataFrame,
) -> None:
    """Assert every property the pipeline promises. Raises on the first failure.

    These are the checks that turn "the notebook ran" into "the output is sound".
    They cost a second and they document, in executable form, what the pipeline
    guarantees.

    Raises:
        AssertionError: If any invariant does not hold.
    """
    # Compare values, not dtypes: the buckets sum to a plain int64 while the
    # counter is a nullable Int64, and Series.equals() would call that a
    # mismatch even when every single value agrees.
    buckets = hourly_intensities[INTENSITY_BUCKETS].sum(axis=1)
    counted = hourly_intensities["intensity_minutes"]
    assert (buckets.to_numpy() == counted.to_numpy()).all(), (
        "The four intensity buckets do not add up to the minutes counted: "
        "some minute was left unclassified."
    )

    assert minute_intensities["Intensity"].notna().all(), (
        "Minutes in the intensities data have no matching METs row."
    )

    assert not minute_mets.duplicated(["Id", "ActivityMinute"]).any(), (
        "Duplicated (Id, ActivityMinute) keys in METs: the mapping is ambiguous."
    )

    # Rounding is deliberately off in the intermediate levels, so this is exact
    hourly_sum = (
        hourly_calories.groupby(
            ["Id", hourly_calories["ActivityHour"].dt.floor("d")]
        )["Calories"]
        .sum()
        .round(6)
        .to_numpy()
    )
    daily_sum = daily_calories["Calories"].round(6).to_numpy()
    assert (hourly_sum == daily_sum).all(), (
        "sum(24 hours) does not match the daily total: rounding leaked into an "
        "intermediate level."
    )

    total = daily_wear["wear_minutes"] + daily_wear["non_wear_minutes"]
    assert (total > 0).all(), "A day has neither worn nor unworn minutes."

    assert daily_calories["Calories"].between(0, 10000).all(), (
        "Daily calories outside the physiologically plausible range."
    )

    print("Invariantes: 6 de 6 correctos.")
