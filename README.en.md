# ⌚ Fitbit Data Integrity Pipeline

**The Fitbit dataset contradicts itself. This pipeline proves it, measures it and corrects it.**

[🇪🇸 Español](README.md) · 🇬🇧 English

[![tests](https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL/actions/workflows/tests.yml/badge.svg)](https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.MD)

> [!NOTE]
> Academic project, **not affiliated** with Bellabeat, Fitbit or Google. "Bellabeat" and "Fitbit" are
> trademarks of their respective owners. The business case is an exercise from the *Google Data
> Analytics Professional Certificate*.

---

## 1. What I found

During the **Prepare** and **Process** phases I validated the source data instead of taking it at face
value. Two inconsistencies showed up that the pre-aggregated daily file silently carries over:

| Finding in the source data | Range 1 | Range 2 |
| :--- | ---: | ---: |
| **Fitbit contradicts itself:** minutes labelled "Lightly Active" (1) whose METs exceeds Fitbit's *own* moderate cut | **43,419** | **44,036** |
| **Fitbit contradicts physiology:** *further* minutes labelled "light" with METs between 30 and 35, moderate under the published 3.0 MET cut | **46,138** | **47,609** |
| **Total mislabelled** against the scientific threshold | **89,557** | **91,645** |
| Hours in `hourlyCalories_merged.csv` with **no minutes at all** in the minute-level file | — | **6 h** = 666 kcal |
| Aggregated files that **do not exist** for range 1 | `dailyCalories`, `dailyIntensities`, `dailySteps`, `sleepDay` | — |

The practical consequence: any analysis starting from the original `dailyActivity.csv` inherits an
intensity classification that is wrong for **more than 90,000 minutes per range**. Measured on range 2,
rebuilding those days from the minute level puts **44.8% of them** (418 of 934) in a different WHO
activity category, and lifts the daily mean of weighted moderate-to-vigorous minutes from
**56.2 to 159.0**.

## 2. What I did

Instead of analysing the pre-aggregated files, I **rebuilt the hourly and daily aggregations from the
minute level**, the only level where the data is original. On that basis, intensity is reclassified from
the METs values using explicit thresholds rather than inheriting the manufacturer's.

## 2b. What it produces

`dailyActivity.csv` — 934 rows, 15 columns. The first four real rows of the 2016-04-12 to 2016-05-12
range, untouched:

| Id | ActivityDay | Calories | SedentaryMinutes | LightActiveMinutes | ModeratelyActiveMinutes | VeryActiveMinutes | Steps | TotalMinutesAsleep | wear_minutes | non_wear_minutes |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1503960366 | 2016-04-12 | 1985.2 | 1074 | 185 | 133 | 48 | 13,158 | 327 | 1364 | 76 |
| 1503960366 | 2016-04-13 | 1797.9 | 1183 | 109 | 104 | 44 | 10,735 | 384 | 1315 | 125 |
| 1503960366 | 2016-04-14 | 1776.6 | 1218 | 99 | 70 | 53 | 10,460 | **(empty)** | 998 | 442 |
| 1503960366 | 2016-04-15 | 1745.2 | 1168 | 131 | 107 | 34 | 9,685 | 412 | 1198 | 242 |

Three things are visible straight from that table:

* **2016-04-14 has no sleep log, and comes out empty — not as "slept 0 minutes".** Filling with zero
  affected 52.8% of the rows and halved the sleep mean from 389.2 to 183.8 min.
* **`wear_minutes` separates "sedentary" from "device not worn".** That same 04-14 has 442 non-wear
  minutes, and `SedentaryMinutes` still counts them: seven hours of a motionless watch that no
  intensity column can tell apart from sitting still.
* **Calories keep their decimals on purpose**, so that the sum of the 24 hours matches the daily total
  exactly. They are shown to one decimal here purely for readability.

**Seventeen files are exported per range**: the three levels (minute, hour, day) of intensity,
calories, steps, sleep and wear time, the minute-level METs, and `dailyActivity.csv`.

---

## 3. How I validated it

Every generated table is compared against its original counterpart. **The two success criteria are
deliberately opposite**, and that is what makes the check meaningful:

| Metric | Expected difference | Original | Generated | Difference | Pass? |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Calories** (control: nothing is corrected) | ≈ 0 | 2,152,150 | 2,151,484 | −666 (−0.03%) | ✅ |
| **Intensity** (corrected on purpose) | Large and positive | 265,969 | 362,002 | +96,033 (+36.1%) | ✅ |

> [!TIP]
> **The 666 calories are not an aggregation error.** They are exactly the 6 hours that exist in the
> hourly file but have no minutes in the minute-level file (all on 2016-05-12).
> **Across the 22,093 hours that do match, the difference is 0.**
>
> And the +36.1% intensity gap **is the correct result**: the correction landing on the 91,645
> mislabelled minutes. A difference of zero would have meant the reclassification never applied.

*(Figures for the 2016-04-12 to 2016-05-12 range, reproducible in section 4.4 of the notebook.)*

---

## 4. How to run it

```bash
git clone https://github.com/MauricioVrx/Fitbit-Data-Cleaning-ETL.git
cd Fitbit-Data-Cleaning-ETL

# Option A - conda
conda env create -f environment.yml
conda activate Fitbit-Data-Cleaning-ETL

# Option B - pip
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

jupyter lab fitbit_minute_data_generator.ipynb
```

### Input data

The dataset is **not included in this repository**. Download it from Kaggle and unzip it into this exact
structure, since the notebook builds its paths from it:

* **Source:** [FitBit Fitness Tracker Data](https://www.kaggle.com/datasets/arashnic/fitbit)
* **Licence:** CC0 1.0 Public Domain, published by **Möbius**

```text
data/
├── mturkfitbit_export_3.12.16-4.11.16/
│   └── Fitabase Data 3.12.16-4.11.16/
│       ├── minuteMETsNarrow_merged.csv
│       ├── minuteIntensitiesNarrow_merged.csv
│       ├── minuteCaloriesNarrow_merged.csv
│       ├── minuteStepsNarrow_merged.csv
│       └── minuteSleep_merged.csv
└── mturkfitbit_export_4.12.16-5.12.16/
    └── Fitabase Data 4.12.16-5.12.16/
        └── (the same five files)
```

Running the full notebook generates `export_data/export_<range>/`, which is not versioned either.

---

## 5. Methodology

| Stage | What happens |
| :--- | :--- |
| **Extract** | The five minute-level files are read as the single source of truth and timestamps are normalised. |
| **Transform · correction** | `np.select` reclassifies each minute's intensity from its METs value. |
| **Transform · aggregation** | `transform_from_minutes` takes the aggregation function as a parameter and produces hourly and daily tables through one shared path, reused by all six data families. |
| **Load** | Minute, hourly and daily CSVs are exported, plus `dailyActivity.csv`, the merged daily file ready for the *Analyze* phase. |

### Intensity thresholds

METs are stored **multiplied by 10** in this dataset (the resting value is 10).
The cut-points come from Ainsworth et al., *[Compendium of Physical Activities](https://pubmed.ncbi.nlm.nih.gov/21681120/)*
(2011), the same ones adopted by ACSM and by the WHO physical activity guidelines.

| Intensity | Real MET | In the dataset | Activity type |
| :---: | :--- | :--- | :--- |
| 0 | ≤ 1.5 MET | **METs ≤ 15** | Sedentary / rest |
| 1 | 1.6 – 2.9 MET | **16 – 29** | Light |
| 2 | 3.0 – 5.9 MET | **30 – 59** | Moderate |
| 3 | ≥ 6.0 MET | **≥ 60** | Vigorous |

> [!IMPORTANT]
> **This is where Fitbit gets it wrong.** Its `Intensity` column matches the physiological definition
> at the sedentary/light boundary — its intensity 0 tops out at 15 and intensity 1 starts at 16 — but
> it places the "moderate" cut at **3.6 MET instead of 3.0**.
>
> That single discrepancy leaves **46,138 minutes** (range 1) and **47,609** (range 2) labelled light
> when they are physiologically moderate. Isolating this threshold change alone — this same pipeline
> run with the 3.6 MET cut against the 3.0 one — moves **22.1% of days (206 of 934)** into a different
> WHO category and lifts the daily mean from **108.2 to 159.0** minutes. The 44.8% in section 1 is
> larger because its baseline is Fitbit's pre-aggregated file, which carries the other
> inconsistencies too.

### Wear-time detection

The minute files cover all 1440 minutes of a day **whether or not the device was worn** (96.7% of days
are complete), so "sedentary" and "not wearing it" are indistinguishable without this step.

The rule is the actigraphy convention from [Troiano et al. (2008)](https://pubmed.ncbi.nlm.nih.gov/18091006/):
a run of **60 or more consecutive minutes with no movement at all** (METs = 10) counts as non-wear.
Minutes covered by a sleep log are exempt, because sleeping with the device on is wear, not non-wear.

Result: **~927 min/day (15.4 h) of actual wear** in range 2, and **78.8%** of days clear the 600-minute
bar the literature asks for before treating a day as valid.

The `wear_minutes` and `non_wear_minutes` columns are **new**; `SedentaryMinutes` is left untouched so
nothing already consuming these files breaks.

---

## 5b. Healthy-behaviour reference values

> [!NOTE]
> **This repository does not classify: it emits the correct minutes.** Behaviour classification lives in
> the *Analyze* phase, in
> [Bellabeat-Strategic-Segmentation-Analysis](https://github.com/MauricioVrx/Bellabeat-Strategic-Segmentation-Analysis).
> This table documents the thresholds it consumes, so every number has a visible source.

| Indicator | Threshold | Source |
| :--- | :--- | :--- |
| Moderate-to-vigorous activity | **150–300 min/week**, counting 1 vigorous minute as 2 moderate | WHO, *[Guidelines on physical activity and sedentary behaviour](https://iris.who.int/items/65310979-92e8-4c98-8092-5a16ca07fc2f)* (2020) |
| Daily steps | Cut-points at **2,735 / 4,930 / 7,126 / 10,000** | Paluch et al., *[Daily Steps and All-Cause Mortality](https://www.jacc.org/doi/10.1016/j.jacc.2023.07.029)*, JACC (2023) |
| Sleep | **≥ 420 min** (7 h) for adults aged 18–64 | National Sleep Foundation |
| Valid day | **≥ 600 min** of recorded wear | Actigraphy convention (Troiano et al., 2008) |

> [!WARNING]
> **These are population-level public health criteria, not individual medical advice.** They classify
> aggregate behaviour in an analysis; they do not assess any particular person.
>
> They also **overestimate** when applied minute by minute: WHO guidance refers to purposeful, sustained
> activity, not isolated minutes. With the corrected cut-points, 32 of 33 users would "meet" the weekly
> minimum, which is not credible. Requiring a minimum wear time before classifying a day is the fix.

---

## 6. Repository structure

| Path | Description | In the repo? |
| :--- | :--- | :---: |
| `src/fitbit_etl/` | **The engine.** Package holding all the pipeline logic | ✅ Yes |
| `tests/` | 40 tests on synthetic data, no Kaggle dependency | ✅ Yes |
| `fitbit_minute_data_generator.ipynb` | **The narrative.** Imports the package, validates and exports | ✅ Yes |
| `environment.yml` · `requirements.txt` · `requirements-dev.txt` | Reproducible environment | ✅ Yes |
| `.github/workflows/tests.yml` | CI: linter and tests on Python 3.10, 3.11 and 3.12 | ✅ Yes |
| `data/` | **Input.** Download it from Kaggle (see §4) | ❌ No — `.gitignore` |
| `export_data/export_<range>/` | **Output.** Minute, hourly and daily CSVs, `*WearTime` included | ❌ No — generated |
| └ `dailyActivity.csv` | Final merged daily file, ready for *Analyze* | ❌ No — generated |

### The package

The logic does not live in the notebook but in an importable, tested package. The notebook is the
narrative and the validation.

| Module | Responsibility |
| :--- | :--- |
| `config.py` | Constants **with their source cited**: METs cut-points, wear-time rules, paths |
| `loading.py` | Reading the raw CSVs and normalising timestamps |
| `transform.py` | Intensity reclassification, non-wear detection, hourly and daily aggregation |
| `pipeline.py` | The shortcuts: one complete step per data family |
| `validation.py` | Comparison against the originals, and invariants that **stop** the pipeline |
| `export.py` | Writing the CSVs and the final daily merge |

### Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest          # 40 tests, under two seconds
ruff check src tests
```

No test needs the Kaggle dataset: they all build their own data. Several are **regression tests**
that pin a real bug found in this pipeline so it cannot come back silently: the sleepless day stored
as zero, the rounding that made hours and days disagree, the orphan minute that blew up 200 lines
later with an unreadable error.

---

## 7. Limitations

> [!WARNING]
> These limitations constrain any conclusion drawn from the generated data. They come from the dataset,
> except the last two, which come from the pipeline and are pending a fix.

| Limitation | Consequence |
| :--- | :--- |
| **n = 34 and 33 users** depending on the range, a convenience sample from Amazon Mechanical Turk | No population representativeness. No proportion should be read with decimals: each user is worth roughly 3 percentage points |
| **The dataset does not record participants' sex** | Nothing specific can be claimed about women users, who are Bellabeat's target audience |
| **Data from March to May 2016** | Nearly a decade old. Habits, hardware and sensor algorithms have all changed |
| **Only 23 of 34 and 24 of 33 users logged sleep** | Any sleep analysis covers a subset, not the full sample |
| **Observational study, no control group** | Every relationship found is a correlation. It supports no causal claim |
| **`SedentaryMinutes` still conflates sedentary time with non-wear** | Left unchanged for compatibility. Use the new `wear_minutes` column to separate the two |
| **Non-wear detection penalises users who never logged sleep** | The 9 users with no sleep records will have their nightly rest counted as non-wear, since nothing exempts it from the 60-minute rule |
| **WHO thresholds applied minute by minute overestimate** | The guidance refers to sustained activity, not isolated minutes. Require ≥ 600 min of wear before classifying a day |

---

## 8. Business context (*Ask* phase)

This repository covers the **Process** phase of a case study for **Bellabeat**, a wellness technology
manufacturer. The question that gives the work its purpose:

> How do consumers use smart wellness devices, and what trends can inform Bellabeat's marketing strategy
> and product development?

The metrics this pipeline makes available for the *Analyze* phase:

| Metric | What it enables |
| :--- | :--- |
| **Minutes per intensity level** | Measuring activity patterns with a METs-corrected classification |
| **Daily and hourly usage consistency** | Telling active from inactive users via `minutes_instances` |
| **Total daily steps** | Basis for distances and goals, aggregated from minute to day |
| **Sleep per night** | Available with the caveat noted in the limitations |

---

## 9. Tech stack

| Component | Tool | Why |
| :--- | :--- | :--- |
| Language | Python 3.10 – 3.12 | All three are tested in CI |
| Data | pandas >= 2.0 | `groupby.agg`, merges, time indexes and the nullable `Int64` dtype |
| Compute | NumPy >= 1.24 | Vectorised `np.select` and `np.where` over ~1.3 M rows |
| Files | `os` | Dynamic creation of output directories |
| Tests | pytest | 40 cases on synthetic data, several of them regression tests |
| Linter | ruff | `E, F, W, I, UP, B, A, C4` over `src/` and `tests/` |
| CI | GitHub Actions | Linter and tests on every push to `main` and `develop` |

---

## 10. Author and licence

**Mauricio Villanueva**
[LinkedIn](https://linkedin.com/in/mauricio-villanueva-rivera) ·
[Tableau](https://public.tableau.com/app/profile/mauricio.villanueva) ·
[Kaggle](https://www.kaggle.com/mvr513)

Code released under the **MIT** licence, see [LICENSE.MD](LICENSE.MD).
The original data is **CC0 1.0** (Möbius) and is **not redistributed**: `data/` and `export_data/`
are in `.gitignore`. Transparency note: an early commit did version a derived minute-level CSV,
before `export_data/` was added to `.gitignore`. It is still in the git history; being CC0, the
decision was not to rewrite history over 3.6 MB compressed.
