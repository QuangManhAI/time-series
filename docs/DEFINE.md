# Project Definition (`DEFINE.md`) — Time Series Analysis & Forecasting

| Field | Value |
| :--- | :--- |
| **Document Type** | Project Definition & Requirements Contract |
| **Status** | Active Specification (Pre-Code Gate 1) |
| **Owner** | Time Series Team |
| **Scope** | Global Course Repository (4 Multi-Track Labs + Medallion Data) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [docs/README.md](README.md), [docs/DESIGN.md](DESIGN.md), [data/README.md](../data/README.md), [docs/assignments/](assignments/) |

---

> [!IMPORTANT]
> **Understand Before Coding (No Vibe Coding):** Before writing implementation code for any lab module, review that lab's track spec (`labs/lab*/README.md`) and `data/README.md`. Always build and verify a working **MVP** for each lab before running hyperparameter sweeps or ablations.

---

## 1. Project Name & Summary

- **Project Name:** `time-series-course`
- **Course Instructor:** PhD Nguyễn Thị Khánh Tiên (`tienntk@ukr.net` / `tienntk@ut.edu.vn`)
- **Domain / Track:** Time Series Analysis & Forecasting (Foundations → Exploration & Data Quality → Supervised ML Forecasting → Multivariate Statistical/ML/DL Forecasting)
- **One-Line Summary:** A modular, reproducible Multi-Track Python codebase backed by a Bronze → Silver → Gold Medallion data lakehouse covering Labs 1–4 of the Time Series course with automated tests, zero-leakage chronological evaluation, and 5W1H reporting.

---

## 2. Problem Statement & Assignment Briefs

- **Problem Statement:** Implement, compare, and analyze end-to-end Time Series workflows—progressing from time-series structure, timestamp hygiene, and the 7-step CRISP-DM pipeline (Lab 1), to ACF/PACF, White Noise tests, STL/classical decomposition, data quality remediation, and seasonal visualization (Lab 2), univariate supervised lag modeling with XGBoost on `AEP_hourly.csv` (Lab 3), and multivariate electricity load + weather forecasting comparing VAR, XGBoost, and LSTM via walk-forward backtesting (Lab 4).
- **Source Briefs (Archived Verbatim):**
  - [Lab 1 PDF](assignments/Lab1_Chapter1_Overview.pdf) — *Chương 1: Tổng quan về dữ liệu chuỗi thời gian*
  - [Lab 2 PDF](assignments/Lab2_Chapter2_Exploration.pdf) — *Chương 2: Khám phá đặc tính dữ liệu chuỗi thời gian & Bài tập thực hành*
  - [Lab 3 PDF](assignments/Lab3_ML_Models.pdf) — *Bài tập thực hành 3: Dự đoán chuỗi thời gian sử dụng Machine Learning models*
  - [Lab 4 PDF](assignments/Lab4_Multivariate_Forecasting.pdf) — *Practice 4: Multivariate Time Series Forecasting (Electricity Load + Weather)*

---

## 3. Target Users & Stakeholders

- **Primary Users:** Team contributors implementing and analyzing Labs 1–4 in parallel without cross-lab tangling or data leakage.
- **Evaluators / Audience:** Course instructor (PhD Nguyễn Thị Khánh Tiên) and lab graders.
- **Required Deliverables:**
  - Medallion data pipelines (`data/bronze/` → `data/silver/` → `data/gold/`).
  - Modular, self-contained runnable Python scripts per lab (`labs/lab*/src/`).
  - Reproducible diagnostic/forecast plots and 5W1H metrics (`labs/lab*/experiments/<exp>/`).
  - Written answers to all lab analysis and end-of-chapter review questions.
  - Per-contributor AI usage logs (`docs/AI-Human-logs/<member>.md`).

---

## 4. Input / Output Specification

| Direction | Name | Format / Schema | Source / Destination | Example |
| :--- | :--- | :--- | :--- | :--- |
| **Input (Bronze)** | Raw Time Series Datasets | `.csv`, `.parquet`, `.h5` | `data/bronze/` | `AirPassengers.csv`, `Daily-Min-Temperatures.csv`, `AEP_hourly.csv`, UCI Electricity Load + Weather, `METR-LA` |
| **Intermediate (Silver / Gold)** | Cleaned & Feature-Engineered Series | `.parquet` / `.csv` / `.npz` | `data/silver/`, `data/gold/` | UTC/ISO resampled hourly table; 24h lag windows & train-fit scaled splits |
| **Output** | Trained Models, Logs, Plots, Metrics | `.pt`, `.json`, `.jsonl`, `.png`, `.md` | `labs/lab*/experiments/<exp>/` | `RMSE`, `MAE`, `MAPE`, `SMAPE`, `MASE`, ACF/PACF, decomposition & forecast plots |

---

## 5. Core Features (MVP First per Lab)

### MVP Scope (Build & Verify First per Lab)
1. **Lab 1 MVP:** Bronze → Silver → Gold ingestion & schema validation utilities + baseline visualization & chronological split helpers.
2. **Lab 2 MVP:** Exercises 1–6 scripts producing ACF/PACF (40 lags), 1000-pt White Noise comparison, STL/classical decomposition, `ffill` vs. interpolation + outlier plots, rolling/seasonal heatmap plots, and data suitability report.
3. **Lab 3 MVP:** `AEP_hourly.csv` Bronze → Silver → Gold lag pipeline + chronological train/test split + `XGBRegressor` + evaluation metrics + lag feature importance.
4. **Lab 4 MVP:** UCI Electricity Load + Weather ($X_{t-24:t} \Rightarrow \text{load}_{t+1}$) 70/15/15 split + `StandardScaler` + VAR baseline + XGBoost + PyTorch `LSTM(64)→LSTM(32)→Dense(1)` + walk-forward evaluation.

### Post-MVP / Advanced Scope
1. Lab 3 advanced: rolling mean/std features, multi-step forecasting, `TimeSeriesSplit` hyperparameter tuning, Random Forest & Linear Regression benchmarks.
2. Lab 4 advanced: Traffic Forecasting on `METR-LA` or `PEMS-BAY` (207 sensors, 5-min intervals, 15/30/60-min horizons).

---

## 6. Technical Constraints

- **Platform & Runtime:** Python `>=3.11, <3.13`, `numpy`, `pandas`, `matplotlib`, `seaborn`, `scikit-learn`, `statsmodels`, `xgboost`, `torch`.
- **Temporal Integrity:** Strictly **no shuffling** of time series splits; scalers and rolling/lag transforms must prevent future data leakage.
- **Engineering Rules:**
  - Modular, self-contained code per lab (`labs/lab*/src/`); no cross-lab imports.
  - Training/evaluation pipelines run in Python scripts; `notebooks/` are strictly for exploration/visualization of artifacts.
  - All Medallion data layers remain local under `data/{bronze,silver,gold}/` (excluded from Git).

---

## 7. Evaluation Criteria & Success Metrics

| Lab | Primary Criterion | Baseline Comparison | Verification Command |
| :--- | :--- | :--- | :--- |
| **Lab 1** | Medallion schema hygiene + 7-step TS pipeline verified | Raw vs. cleaned Silver checks | `pytest labs/lab1_ts_foundations/tests -v` |
| **Lab 2** | All 6 exercises + 12 review questions verified with plots | White noise vs. `AirPassengers` ACF; `ffill` vs. interpolation | `pytest labs/lab2_ts_exploration/tests -v` |
| **Lab 3** | `XGBRegressor` trained chronologically on `AEP_hourly` + feature importance | XGBoost vs. Linear Regression / Random Forest | `pytest labs/lab3_ml_forecasting/tests -v` |
| **Lab 4** | VAR, XGBoost, and LSTM walk-forward evaluated (`RMSE`, `MAE`, `MAPE`) | VAR baseline vs. XGBoost vs. LSTM | `pytest labs/lab4_multivariate_forecasting/tests -v` |

---

## 8. Explicit Non-Goals (Out of Scope)

- Production REST/streaming deployment infrastructure outside documented design notes (unless added in a dedicated future phase).
- Training loops embedded inside Jupyter notebooks without CLI/script parity.

---

## 9. Locked Objective

```text
Deliver a clean Medallion (bronze/silver/gold) data architecture and 4 modular, reproducible Multi-Track labs covering Time Series Foundations, Exploration & Quality, ML Forecasting (XGBoost), and Multivariate Forecasting (VAR, XGBoost, LSTM) with zero temporal leakage and full 5W1H reporting.
```
