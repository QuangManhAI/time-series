# System Design & Architecture (`DESIGN.md`) — Time Series Analysis & Forecasting

| Field | Value |
| :--- | :--- |
| **Document Type** | System Design, Medallion & Multi-Track Architecture |
| **Status** | Active Design (Pre-Code Gate 2) |
| **Owner** | Time Series Team |
| **Scope** | Global Course Repository (Archetype B: Multi-Track + Medallion Data) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [docs/DEFINE.md](DEFINE.md), [docs/README.md](README.md), [data/README.md](../data/README.md), [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](../agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md) |

---

> [!IMPORTANT]
> This repository combines **Archetype B: Multi-Track / Feature-Modular Layout** (`labs/lab1..lab4/`) with a **Medallion Data Lakehouse** (`data/bronze/`, `data/silver/`, `data/gold/`) so each lab develops independently over clean, versioned, leakage-free data layers.

---

## 1. System Architecture

```mermaid
flowchart TB
    ROOT["Global Core (agents/, docs/, src/utils/, tests/)"]
    MED["Medallion Data (data/bronze/ → data/silver/ → data/gold/)"]
    L1["labs/lab1_ts_foundations/\n(CRISP-DM TS Pipeline & Medallion Setup)"]
    L2["labs/lab2_ts_exploration/\n(ACF/PACF, White Noise, STL, Data Quality)"]
    L3["labs/lab3_ml_forecasting/\n(AEP_hourly Lags, XGBoost, TimeSeriesSplit)"]
    L4["labs/lab4_multivariate_forecasting/\n(Electricity+Weather: VAR, XGBoost, LSTM)"]

    ROOT -->|"shared seeding, logging, metrics, rules"| L1 & L2 & L3 & L4
    MED -->|"bronze → silver → gold artifacts"| L1 & L2 & L3 & L4
```

- **Isolation Rule:** Each lab (`labs/lab*`) owns its own `src/`, `tests/`, `configs/`, `notebooks/`, `docs/`, and `experiments/<experiment>/`. Lab tracks never import internal modules from other lab tracks directly; shared utilities (seeding, logging, forecast metrics `MAE`/`RMSE`/`MAPE`/`SMAPE`/`MASE`, Medallion path helpers) live in root `src/utils/`.

---

## 2. Modules & Responsibilities

| Module / Track | Path | Responsibility |
| :--- | :--- | :--- |
| Medallion Data Lakehouse | `data/{bronze,silver,gold}/` | Immutable raw ingestion (`bronze`), cleaned/ISO-normalized/resampled series (`silver`), feature-engineered & chronological splits (`gold`) |
| Root Shared Utilities | `src/utils/` | Shared deterministic seeding, run logger, forecast metrics, Medallion path helpers (zero lab-specific coupling) |
| Lab 1 Track | `labs/lab1_ts_foundations/` | Time series types, timestamp hygiene, 7-step workflow, Bronze → Silver → Gold baseline pipeline |
| Lab 2 Track | `labs/lab2_ts_exploration/` | ACF/PACF (40 lags), White Noise check, STL/classical decomposition, missing/outlier remediation, seasonal plots & report |
| Lab 3 Track | `labs/lab3_ml_forecasting/` | `AEP_hourly.csv` supervised lag framing, chronological split, `XGBRegressor`, rolling stats, `TimeSeriesSplit`, RF comparison |
| Lab 4 Track | `labs/lab4_multivariate_forecasting/` | UCI Electricity Load + Weather (`24h -> t+1`): VAR (ADF + AIC/BIC), XGBoost (lags + rolling), LSTM (`64->32->1`), walk-forward validation, `METR-LA`/`PEMS-BAY` |

---

## 3. Folder Structure

- **Chosen Archetype:** **Multi-Track / Feature-Modular** + **Medallion Data Architecture**.
- **Per-Lab Substructure:** Every `labs/<lab_name>/` mirrors the self-contained layout:
  ```text
  labs/<lab_name>/
  ├── README.md                  # Lab objectives, exercises, & analysis questions
  ├── src/                       # Modular Python pipelines & models
  ├── tests/                     # Fast CPU unit & smoke tests for this lab
  ├── configs/                   # YAML hyperparameter & feature configs
  ├── notebooks/                 # Analysis & report plotting notebooks ONLY
  ├── docs/                      # Lab-scoped phase specs, trackers, experiments, & bugs
  │   ├── phases/
  │   ├── progress/
  │   ├── experiments/
  │   └── bugs/
  └── experiments/
      └── <experiment>/          # Isolated per-experiment artifacts (see example/)
          ├── checkpoints/
          ├── plots/
          ├── results/README.md
          └── runs/
  ```

---

## 4. Data Flow (Medallion + Lab Execution)

1. **Bronze Ingestion (`data/bronze/`):** Raw source files (`AirPassengers.csv`, `Daily-Min-Temperatures.csv`, `AEP_hourly.csv`, UCI Load+Weather, `METR-LA`/`PEMS-BAY`) land unmodified.
2. **Silver Conformance (`data/silver/`):** Scripts parse timestamps to ISO/UTC, remove duplicates, sort chronologically, resample to regular frequency, and impute/flag missing values & outliers.
3. **Gold Feature Engineering (`data/gold/`):** Scripts split data **chronologically** (e.g., 80/20 or 70/15/15), fit scalers (`StandardScaler`) **exclusively on train**, generate lags/rolling/calendar features or 3D sequence tensors `(N, L, C)`, and persist Gold artifacts.
4. **Modeling, Backtesting & Reporting (`labs/<lab>/experiments/<exp>/`):** CLI scripts train VAR / XGBoost / Random Forest / PyTorch LSTM, execute walk-forward validation, and save metrics (`.json`), run logs (`.jsonl`), checkpoints (`.pt`), and plots (`.png`).

---

## 5. Interfaces / APIs

| Interface Type | Recommended Contract | Notes |
| :--- | :--- | :--- |
| **Medallion Pipeline** | `ingest_bronze(...)`, `build_silver(...)`, `build_gold(...)` | Pure, deterministic functions with zero future leakage |
| **Forecaster Interface** | `fit(X_train, y_train, ...)`, `predict(X_test) -> np.ndarray` | Uniform evaluation across VAR, XGBoost, RF, and LSTM |
| **CLI Runner** | `python -m labs.<lab>.src.<script> --config labs/<lab>/configs/<cfg>.yaml` | Persists outputs to `labs/<lab>/experiments/<exp>/` |
| **Lab Test Suite** | `pytest labs/<lab>/tests -v` | Fast (<10s) synthetic-series CPU smoke/unit tests |

---

## 6. Milestones & Phase Roadmap (MVP First)

| Milestone | Lab Track | MVP Deliverable | Full / Advanced Deliverable | Status |
| :--- | :--- | :--- | :--- | :--- |
| Milestone 1 | [Lab 1](../labs/lab1_ts_foundations/README.md) | Medallion skeleton + timestamp/resampling + baseline split/metrics | Reusable Bronze/Silver/Gold validators & plots | Ready to Start |
| Milestone 2 | [Lab 2](../labs/lab2_ts_exploration/README.md) | Exercises 1–6 scripts + plots on `AirPassengers` / daily series | Full report + all 12 review question answers | Ready to Start |
| Milestone 3 | [Lab 3](../labs/lab3_ml_forecasting/README.md) | `AEP_hourly` lag matrix + chronological split + `XGBRegressor` | Rolling features, multi-step, `TimeSeriesSplit`, RF & Linear Reg | Ready to Start |
| Milestone 4 | [Lab 4](../labs/lab4_multivariate_forecasting/README.md) | Load+Weather 70/15/15 + VAR + XGBoost + LSTM (`24->1`) | Walk-forward backtesting, 6 analysis answers, `METR-LA`/`PEMS-BAY` | Ready to Start |

---

## 7. Technical Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation / Fallback Plan |
| :--- | :---: | :---: | :--- |
| **Temporal Data Leakage (Shuffled splits / Full-dataset scaling)** | High | High | Enforce chronological slicing and train-only scaler fitting in Gold builders and unit tests. |
| **Irregular Intervals & DST Timestamp Artifacts (`AEP_hourly.csv`)** | Medium | Medium | Handle DST duplicates/gaps explicitly during Bronze → Silver conversion (`tz_convert('UTC')` or documented aggregation). |
| **VAR Non-Stationarity or Collinearity (Lab 4)** | Medium | Medium | Run ADF test per variable, difference non-stationary series, and select lag $p$ via AIC/BIC. |
| **LSTM Overfitting on Hourly Load+Weather (Lab 4)** | Medium | Medium | Monitor validation MSE loss, apply early stopping / weight decay / dropout, and compare against XGBoost baseline. |
