# Lab 1 — Time Series Foundations & Medallion Pipeline (`lab1_ts_foundations`)

| Field | Value |
| :--- | :--- |
| **Document Type** | Lab Track Specification |
| **Status** | Active Specification |
| **Owner** | Time Series Team |
| **Scope** | Lab 1 Track (`labs/lab1_ts_foundations/`) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-16T20:17:00+07:00 |
| **Reference** | [Lab1_Chapter1_Overview.pdf](../../docs/assignments/Lab1_Chapter1_Overview.pdf), [data/README.md](../../data/README.md), [docs/DEFINE.md](../../docs/DEFINE.md), [docs/DESIGN.md](../../docs/DESIGN.md) |

---

## 1. Objectives

- Understand core Time Series concepts:
  - Series types: **Univariate**, **Multivariate**, **Irregular** (requires resampling), **High-frequency**.
  - **Timestamp** hygiene (ISO formatting, timezone normalization, duplicate removal, missing interval checks).
  - **Stationarity** (constant mean, variance, autocorrelation over time) and **ACF / PACF**.
  - Structural components: **Trend**, **Seasonality**, **Cyclic** (non-fixed period), and **Noise**.
- Master the 7-step Time Series mining lifecycle (CRISP-DM adapted):
  1. Data Collection → 2. Preprocessing → 3. EDA → 4. Feature Engineering → 5. Model Selection → 6. Train & Evaluation (chronological split, rolling CV, backtesting) → 7. Forecast & Deployment.
- Build and validate the **Bronze → Silver → Gold** Medallion pipeline and verify the Python Time Series stack (`pandas`, `numpy`, `statsmodels`, `scikit-learn`, `xgboost`, `torch`, `matplotlib`/`seaborn`).

---

## 2. Datasets & Medallion Mapping

- **Primary Reference Dataset:** Suggested starter series (`AirPassengers.csv`, `Daily-Min-Temperatures.csv`, or domain sample series) ingested into `data/bronze/`.
- **Medallion Flow:**
  - **Bronze (`data/bronze/`):** Raw, unmodified source CSV/Parquet files.
  - **Silver (`data/silver/`):** Standardized ISO/UTC timestamps, deduplicated index, regular-frequency resampled series, missing-value & outlier flags.
  - **Gold (`data/gold/`):** Basic lag (`lag-1`, `lag-7`, `lag-30`), rolling (`mean`, `std`, `min`, `max`), and calendar (`hour`, `day`, `week`, `month`, `quarter`, `holiday_flag`) features ready for modeling.

---

## 3. Practical Exercises

1. **Time Series Ingestion & Schema Inspection (Bronze → Silver):**
   - Load raw time series data, inspect structure, verify monotonic timestamps, unify timezone/ISO format, detect duplicate timestamps and missing intervals, and resample irregular series to a uniform frequency.
2. **Visualization & Structural Decomposition:**
   - Generate Line, Bar, Area, and Trend comparison charts (cf. Chapter 1 slide §4) and inspect Trend vs. Seasonality vs. Residual structure.
3. **Baseline Feature Generation (Silver → Gold):**
   - Implement reusable lag, rolling window, and calendar feature extractors with zero future leakage, plus chronological train/test splitting (no shuffling) and baseline metric computation (`MAE`, `RMSE`, `MAPE`, `SMAPE`, `MASE`).

---

## 4. Required Checkpoints & Readiness Criteria

- Verify all 7 pipeline stages map cleanly to the Medallion layers (`bronze → silver → gold`).
- Confirm no temporal shuffling or future leakage exists in any preprocessing or feature-engineering helper.
- Document dataset schema, sampling interval, and baseline diagnostics before moving to Lab 2–4.

---

## 5. Lab Layout

- Code: `labs/lab1_ts_foundations/src/`
- Tests: `labs/lab1_ts_foundations/tests/`
- Configs: `labs/lab1_ts_foundations/configs/`
- Notebooks (analysis/plots only): `labs/lab1_ts_foundations/notebooks/`
- Docs: `labs/lab1_ts_foundations/docs/` (`phases/`, `progress/`, `experiments/`, `bugs/`)
- Experiment outputs: `labs/lab1_ts_foundations/experiments/<experiment>/` (`runs/`, `results/`, `plots/`, `checkpoints/`)

---

## 6. Implementation Status (AirPassengers)

| Exercise | Code | Output |
| :--- | :--- | :--- |
| 1. Ingestion & schema (Bronze → Silver) | [`src/ingestion.py`](src/ingestion.py), [`src/preprocessing.py`](src/preprocessing.py) | `data/bronze/AirPassengers.csv`, `data/silver/airpassengers_silver_monthly.csv` |
| 2. Visualization & decomposition | [`src/visualization.py`](src/visualization.py) | `experiments/airpassengers_baseline/plots/01–13_*.png` |
| 3. Features, split & baseline metrics (Silver → Gold) | [`src/features.py`](src/features.py), [`src/evaluation.py`](src/evaluation.py) | `data/gold/airpassengers_gold_monthly.csv`, `experiments/airpassengers_baseline/results/` |

- **Run:** `python -m labs.lab1_ts_foundations.src.run_pipeline` (config: [`configs/config_airpassengers.yaml`](configs/config_airpassengers.yaml)).
- **Tests:** `pytest labs/lab1_ts_foundations -q`.
- **Walkthrough (VI):** [`notebooks/01_airpassengers_foundations.ipynb`](notebooks/01_airpassengers_foundations.ipynb).
- **Report:** [`docs/experiments/EXP_01_AIRPASSENGERS_BASELINE.md`](docs/experiments/EXP_01_AIRPASSENGERS_BASELINE.md).
- **Monthly adaptation:** the slide's `lag-7 / lag-30` and `hour/day` features target daily or hourly data. For this monthly series they become `lag-1,2,3,12`, rolling windows `3/6/12`, and calendar features without the constant `hour/day`.

