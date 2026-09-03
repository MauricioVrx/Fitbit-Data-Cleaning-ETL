# ⌚ Fitbit Data Integrity Pipeline

**The Fitbit dataset contradicts itself. This pipeline proves it, measures it and corrects it.**

[🇪🇸 Español](README.md) · 🇬🇧 English

> [!NOTE]
> Academic project, **not affiliated** with Bellabeat, Fitbit or Google. "Bellabeat" and "Fitbit" are
> trademarks of their respective owners. The business case is an exercise from the *Google Data
> Analytics Professional Certificate*.

---

## 1. What I found

During the **Prepare** and **Process** phases I validated the source data instead of taking it at face
value. Two inconsistencies showed up that the pre-aggregated daily file silently carries over:

| Finding in the source data | Verified magnitude |
| :--- | ---: |
| Minutes labelled **"Lightly Active"** (value 1) whose **METs value means "Moderate" or "Very Active"** (> 35) | **43,419** (range 1) · **44,036** (range 2) |
| Hours present in `hourlyCalories_merged.csv` with **no minutes at all** in the minute-level file | **6 hours** = 666 kcal |
| Aggregated files that simply **do not exist** for range 1 | `dailyCalories`, `dailyIntensities`, `dailySteps`, `sleepDay` |

The practical consequence: any analysis starting from the original `dailyActivity.csv` inherits an
intensity classification that the dataset itself contradicts across tens of thousands of minutes.

## 2. What I did

Instead of analysing the pre-aggregated files, I **rebuilt the hourly and daily aggregations from the
minute level**, the only level where the data is original. On that basis, intensity is reclassified from
the METs values using explicit thresholds rather than inheriting the manufacturer's.

## 3. How I validated it

Every generated table is compared against its original counterpart. **The two success criteria are
deliberately opposite**, and that is what makes the check meaningful:

| Metric | Expected difference | Original | Generated | Difference | Pass? |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Calories** (control: nothing is corrected) | ≈ 0 | 2,152,150 | 2,151,484 | −666 (−0.03%) | ✅ |
| **Intensity** (corrected on purpose) | Large and positive | 265,969 | 318,752 | +52,783 (+19.8%) | ✅ |

> [!TIP]
> **The 666 calories are not an aggregation error.** They are exactly the 6 hours that exist in the
> hourly file but have no minutes in the minute-level file (all on 2016-05-12).
> **Across the 22,093 hours that do match, the difference is 0.**
>
> And the +19.8% intensity gap **is the correct result**: it is the correction taking effect. A
> difference of zero would have meant the reclassification never applied.

*(Figures for the 2016-04-12 to 2016-05-12 range, reproducible in section 5.4 of the notebook.)*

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
| **Transform · aggregation** | `transform_from_minutes` takes the aggregation function as a parameter and produces hourly and daily tables through one shared path, reused by all five data families. |
| **Load** | Minute, hourly and daily CSVs are exported, plus `dailyActivity.csv`, the merged daily file ready for the *Analyze* phase. |

### Intensity thresholds

METs are stored **multiplied by 10** in this dataset (the resting value is 10).

| Intensity | METs range | Activity type |
| :---: | :--- | :--- |
| 0 | METs < 15 | Sedentary / rest |
| 1 | 15 ≤ METs < 35 | Light |
| 2 | 35 ≤ METs < 60 | Moderate |
| 3 | METs ≥ 60 | Very active |

---

## 6. Repository structure

| Path | Description | In the repo? |
| :--- | :--- | :---: |
| `fitbit_minute_data_generator.ipynb` | The complete ETL pipeline | ✅ Yes |
| `environment.yml` · `requirements.txt` | Reproducible environment | ✅ Yes |
| `data/` | **Input.** Download it from Kaggle (see §4) | ❌ No — `.gitignore` |
| `export_data/export_<range>/` | **Output.** Minute, hourly and daily CSVs | ❌ No — generated |
| └ `dailyActivity.csv` | Final merged daily file, ready for *Analyze* | ❌ No — generated |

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
| **No device wear detection** | `SedentaryMinutes` conflates "sedentary" with "not wearing the watch". The dataset cannot separate them |
| **Only 23 of 34 and 24 of 33 users logged sleep** | Any sleep analysis covers a subset, not the full sample |
| **Observational study, no control group** | Every relationship found is a correlation. It supports no causal claim |
| ⚠️ **Pipeline:** hourly and daily values are rounded to integers independently | The sum of a day's 24 hours may differ from the daily total by ±1 unit |
| ⚠️ **Pipeline:** days with no sleep record are currently exported as `0` | "Not wearing the watch" and "slept 0 minutes" are indistinguishable in `TotalMinutesAsleep`. Filter with `SleepsInstances > 0`. Pending change to null |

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
| Language | Python 3.11 | Data manipulation and automation |
| Data | pandas | `groupby.agg`, merges and time indexes |
| Compute | NumPy | Vectorised `np.select` and `np.where` over ~1.3 M rows |
| Files | `os` | Dynamic creation of output directories |

---

## 10. Author and licence

**Mauricio Villanueva**
[LinkedIn](https://linkedin.com/in/mauricio-villanueva-rivera) ·
[Tableau](https://public.tableau.com/app/profile/mauricio.villanueva) ·
[Kaggle](https://www.kaggle.com/mvr513)

Code released under the **MIT** licence, see [LICENSE.MD](LICENSE.MD).
The original data is **CC0 1.0** (Möbius) and is **not redistributed** in this repository.
