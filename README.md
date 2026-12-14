# Time Series Analysis & Forecasting — Multi-Track & Medallion Repository

- **Motivation/Background**: Built from **Project_template** using the **Multi-Track / Feature-Modular** lab layout combined with a **Medallion (`bronze / silver / gold`)** data lakehouse so Labs 1–4 can be developed, tested, and analyzed independently without temporal data leakage or code tangling.
- **Purpose**: Central project overview, problem statement, 4-lab track index, Medallion data architecture, installation/test manual, and empirical results hub.
- **Instructor:** PhD Nguyễn Thị Khánh Tiên (`tienntk@ukr.net` / `tienntk@ut.edu.vn`)
- **References**: `docs/DEFINE.md`, `docs/DESIGN.md`, `data/README.md`, `docs/assignments/`, `docs/AI-Human-logs/`, `agents/rules/`.
- **Created**: 2026-12-14T21:55:00+07:00
- **Last Updated**: 2026-12-14T21:55:00+07:00

---

## 1. Project Overview & Problem Statement

- **Project Summary:** A structured Python + Statsmodels + Scikit-learn + XGBoost + PyTorch workspace covering all 4 practical labs of the Time Series course—progressing from Time Series Foundations & CRISP-DM pipeline setup (Lab 1), to ACF/PACF, White Noise, STL Decomposition, Data Quality, & Visualization (Lab 2), Supervised Lag Engineering & XGBoost on `AEP_hourly.csv` (Lab 3), and Multivariate Electricity Load + Weather Forecasting with VAR, XGBoost, LSTM, and Walk-forward Backtesting (Lab 4).
- **Problem Statement:** Time series projects easily suffer from temporal leakage (shuffled splits or fitting scalers on test data), inconsistent timestamp/timezone hygiene, and tangled single-script notebooks. This repository enforces a **Bronze → Silver → Gold** Medallion data flow paired with isolated lab tracks (`labs/lab*`), 5W1H result reporting, and automated smoke tests.

---

## 2. Main Features & 4-Lab Tracks

| Track | Folder | Topic | Datasets & Methods | Assignment PDF |
| :--- | :--- | :--- | :--- | :--- |
| **Lab 1** | [`labs/lab1_ts_foundations/`](labs/lab1_ts_foundations/README.md) | Tổng quan & Nền tảng Chuỗi thời gian | Starter TS · 7-step CRISP-DM TS pipeline, Timestamp hygiene, Bronze → Silver → Gold setup | [Lab1_Chapter1_Overview.pdf](docs/assignments/Lab1_Chapter1_Overview.pdf) |
| **Lab 2** | [`labs/lab2_ts_exploration/`](labs/lab2_ts_exploration/README.md) | Khám phá đặc tính & Chất lượng dữ liệu | `AirPassengers`, `Daily-Min-Temperatures.csv` · ACF/PACF (40 lags), White Noise, STL/Classical Decomposition, Missing/Outliers, Heatmaps | [Lab2_Chapter2_Exploration.pdf](docs/assignments/Lab2_Chapter2_Exploration.pdf) |
| **Lab 3** | [`labs/lab3_ml_forecasting/`](labs/lab3_ml_forecasting/README.md) | Dự đoán Chuỗi thời gian với ML | `AEP_hourly.csv` (Hourly Energy Consumption) · Lag features, XGBoost Regressor, Rolling stats, `TimeSeriesSplit`, RF & Linear Reg comparison | [Lab3_ML_Models.pdf](docs/assignments/Lab3_ML_Models.pdf) |
| **Lab 4** | [`labs/lab4_multivariate_forecasting/`](labs/lab4_multivariate_forecasting/README.md) | Multivariate Forecasting & Backtesting | UCI Electricity Load + Weather (`load, temp, humidity, wind`), `METR-LA` / `PEMS-BAY` · VAR, XGBoost, LSTM, Walk-forward Validation | [Lab4_Multivariate_Forecasting.pdf](docs/assignments/Lab4_Multivariate_Forecasting.pdf) |

---

## 3. System & Medallion Architecture

```mermaid
flowchart LR
    GOV["agents/ (Constitutional Rules & Templates)"]
    SPECS["docs/ (DEFINE.md, DESIGN.md, assignments/, AI-Human-logs/)"]
    UTILS["src/utils/ (Shared Seeding, Logging, Metrics Helpers)"]
    DATA["data/ Medallion Lakehouse\nbronze/ → silver/ → gold/"]
    LABS["labs/lab{1..4}_*/ (Isolated src/, tests/, configs/, experiments/)"]

    GOV --> LABS
    SPECS --> LABS
    UTILS --> LABS
    DATA --> LABS
```

---

## 4. Folder Structure

```text
time-series/
├── agents/                            # Immutable governance rules & document templates
├── data/                              # Medallion data lakehouse (local data files gitignored)
│   ├── README.md                      # Bronze → Silver → Gold contracts & anti-leakage rules
│   ├── bronze/                        # Immutable raw landing datasets
│   ├── silver/                        # Cleaned, UTC/ISO-normalized, resampled series
│   └── gold/                          # Feature-engineered, scaled, chronological splits
├── docs/
│   ├── README.md                      # Master docs index
│   ├── DEFINE.md                      # Course-wide problem, I/O, constraints, eval criteria
│   ├── DESIGN.md                      # Multi-Track + Medallion architecture, APIs, roadmap
│   ├── assignments/                   # Original slide & exercise PDFs (Labs 1–4)
│   ├── AI-Human-logs/                 # Per-contributor AI usage accountability logs
│   ├── references/                    # Tool guides, API recipes, & Git/CI SOPs
│   └── shared/                        # Agent setup SOP & handoff template
├── labs/                              # Multi-Track self-contained lab units
│   ├── lab1_ts_foundations/           # src/, tests/, configs/, notebooks/, docs/, experiments/<exp>/
│   ├── lab2_ts_exploration/           # src/, tests/, configs/, notebooks/, docs/, experiments/<exp>/
│   ├── lab3_ml_forecasting/           # src/, tests/, configs/, notebooks/, docs/, experiments/<exp>/
│   └── lab4_multivariate_forecasting/ # src/, tests/, configs/, notebooks/, docs/, experiments/<exp>/
├── src/                               # Shared repository utilities (src/utils/)
├── requirements/                      # Dependency specs (pandas, statsmodels, xgboost, torch)
├── pyproject.toml                     # Editable packaging discovering src* and labs*
└── tests/                             # Global repository smoke tests (tests/test_smoke.py)
```

---

## 5. Installation, Run & Test

### Installation
```bash
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\activate      # Windows (source .venv/bin/activate on Linux/macOS)

# 2. Install dependencies & editable package
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### Run & Verify
```bash
# Repository-wide smoke tests
pytest tests/ -v -m "not gpu"

# Lab-specific tests (run independently per lab)
pytest labs/lab1_ts_foundations/tests -v
pytest labs/lab2_ts_exploration/tests -v
pytest labs/lab3_ml_forecasting/tests -v
pytest labs/lab4_multivariate_forecasting/tests -v

# Linter & package import check
ruff check src labs tests
python -c "import src, labs; print('Multi-track imports verified!')"
```

---

## 6. Results (5W1H Summary)

Populate as each lab milestone completes per [agents/rules/RESULTS_REPORTING.md](agents/rules/RESULTS_REPORTING.md):

| Lab Track | Dataset | Models / Methods | Key Metrics | Artifact Path |
| :--- | :--- | :--- | :---: | :--- |
| Lab 1 | Starter Time Series | Medallion Pipeline & Baseline Diagnostics | `TBD` | `labs/lab1_ts_foundations/experiments/` |
| Lab 2 | `AirPassengers` / `Daily-Min-Temperatures` | ACF/PACF, White Noise, STL/Classical Decomp | `TBD` | `labs/lab2_ts_exploration/experiments/` |
| Lab 3 | `AEP_hourly.csv` | XGBoost vs. Linear Regression / Random Forest | `TBD` | `labs/lab3_ml_forecasting/experiments/` |
| Lab 4 | UCI Electricity Load + Weather (`METR-LA` Adv.) | VAR vs. XGBoost vs. LSTM (`RMSE`, `MAE`, `MAPE`) | `TBD` | `labs/lab4_multivariate_forecasting/experiments/` |
