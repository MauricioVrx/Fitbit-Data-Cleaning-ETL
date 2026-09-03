"""Project-wide constants.

Every threshold is traced back to its source. Nothing here is a magic number:
if a value cannot be justified from published guidance, it does not belong in
this file.
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------------
# Data layout
# --------------------------------------------------------------------------

#: Root folder holding the Kaggle exports. Override with FITBIT_DATA_ROOT to run
#: against a copy kept elsewhere without moving 2.7 M rows around.
DATA_ROOT = os.environ.get("FITBIT_DATA_ROOT", "./data")

#: Where the generated CSVs are written. Not versioned (see .gitignore).
EXPORT_ROOT = os.environ.get("FITBIT_EXPORT_ROOT", "./export_data")

#: The two exports published in the Kaggle dataset, by date range.
DATE_RANGES: list[str] = ["3.12.16-4.11.16", "4.12.16-5.12.16"]

#: The five minute-level files the pipeline needs from each export.
REQUIRED_MINUTE_FILES: list[str] = [
    "minuteMETsNarrow_merged.csv",
    "minuteIntensitiesNarrow_merged.csv",
    "minuteCaloriesNarrow_merged.csv",
    "minuteStepsNarrow_merged.csv",
    "minuteSleep_merged.csv",
]

#: Timestamp format used across every raw Fitbit file.
FITBIT_DATETIME_FORMAT = "%m/%d/%Y %I:%M:%S %p"


def base_dir(date_range: str, data_root: str | None = None) -> str:
    """Directory holding the raw files for one date range.

    Args:
        date_range (str): Folder suffix, e.g. ``'4.12.16-5.12.16'``.
        data_root (str): Overrides :data:`DATA_ROOT`, mostly for tests.

    Returns:
        str: Path of the form ``<root>/mturkfitbit_export_<range>/Fitabase Data <range>``.
    """
    root = DATA_ROOT if data_root is None else data_root
    return f"{root}/mturkfitbit_export_{date_range}/Fitabase Data {date_range}"


def export_dir(date_range: str, export_root: str | None = None) -> str:
    """Directory the generated CSVs for one date range are written to."""
    root = EXPORT_ROOT if export_root is None else export_root
    return f"{root}/export_{date_range}"


# --------------------------------------------------------------------------
# Intensity thresholds
# --------------------------------------------------------------------------
# METs are stored MULTIPLIED by 10 in this dataset: the resting value is 10 (1.0 MET).
#
# Cut-points from Ainsworth et al., "Compendium of Physical Activities" (2011),
# the same ones adopted by ACSM and by the WHO 2020 physical activity guidelines.
# https://pubmed.ncbi.nlm.nih.gov/21681120/
#
#     Sedentary   <= 1.5 MET   ->  METs <= 15
#     Light        1.6-2.9 MET ->  METs 16-29
#     Moderate     3.0-5.9 MET ->  METs 30-59
#     Vigorous    >= 6.0 MET   ->  METs >= 60
#
# Fitbit's own Intensity column agrees on the sedentary/light boundary -- its
# Intensity 0 tops out at 15 and Intensity 1 starts at 16 -- but places the
# moderate cut at 3.6 MET instead of 3.0. That single discrepancy leaves 89,557
# minutes (range 1) and 91,645 (range 2) labelled light when they are
# physiologically moderate, so the published cut-point is used instead.

#: The dataset stores METs multiplied by this factor.
METS_SCALE = 10

#: Minimum METs for intensity 3, 2 and 1 respectively. Descending on purpose:
#: ``set_intensity_ranges`` evaluates them in order and takes the first match.
INTENSITY_MIN_METS: list[int] = [60, 30, 16]

#: Human-readable names, indexed by the intensity value the pipeline emits.
INTENSITY_LABELS: list[str] = ["Sedentary", "Light", "Moderate", "Vigorous"]

#: Column names produced for each intensity level, same order as the labels.
INTENSITY_BUCKETS: list[str] = [
    "SedentaryMinutes",
    "LightActiveMinutes",
    "ModeratelyActiveMinutes",
    "VeryActiveMinutes",
]

# --------------------------------------------------------------------------
# Wear-time detection
# --------------------------------------------------------------------------
# The minute files cover all 1440 minutes of a day whether or not the device was
# on the wrist, so "sedentary" and "not worn" are indistinguishable without this.
# Rule from Troiano et al., "Physical activity in the United States measured by
# accelerometer" (2008): a run of consecutive minutes with no movement at all is
# non-wear. https://pubmed.ncbi.nlm.nih.gov/18091006/

#: METs value meaning complete rest (1.0 MET on the x10 scale).
RESTING_METS = 10

#: Minimum length in minutes of a motionless run before calling it non-wear.
NON_WEAR_MIN_MINUTES = 60

#: Minutes of recorded wear a day needs before it is worth classifying.
#: Actigraphy convention; used by consumers, not enforced here.
VALID_DAY_MIN_WEAR_MINUTES = 600

MINUTES_PER_DAY = 1440

# --------------------------------------------------------------------------
# Healthy-behaviour benchmarks
# --------------------------------------------------------------------------
# Deliberately NOT defined here. This package is the *Process* phase: it emits
# corrected minutes and does not classify behaviour. The WHO activity, step and
# sleep thresholds live with the analysis that applies them, in
# Bellabeat-Strategic-Segmentation-Analysis/src/bellabeat/config.py, and are
# documented for readers in the "Referencias de comportamiento saludable"
# section of the README. Duplicating them here would create two sources of
# truth for the same numbers.
