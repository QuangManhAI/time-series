# Lab 3 — Univariate Time Series Forecasting with ML Models (`lab3_ml_forecasting`)

| Field | Value |
| :--- | :--- |
| **Document Type** | Lab Track Specification |
| **Status** | Active Specification |
| **Owner** | Time Series Team |
| **Scope** | Lab 3 Track (`labs/lab3_ml_forecasting/`) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [Lab3_ML_Models.pdf](../../docs/assignments/Lab3_ML_Models.pdf), [data/README.md](../../data/README.md), [docs/DEFINE.md](../../docs/DEFINE.md), [docs/DESIGN.md](../../docs/DESIGN.md) |

---

## 1. Objectives

- Reframe a univariate time series forecasting problem ($y_t \rightarrow y_{t+1}$) into **supervised tabular learning**.
- Train and evaluate **XGBoost Regressor** on engineered lag and rolling features without temporal leakage.
- Interpret model behavior through **feature importance** across lag horizons and compare against Linear Regression, Random Forest, and ARIMA.

---

## 2. Dataset & Medallion Mapping

- **Dataset:** **Hourly Energy Consumption** (`AEP_hourly.csv`) — >10 years of hourly PJM energy consumption in Megawatts (Kaggle: `robikscube/hourly-energy-consumption?select=AEP_hourly.csv`).
- **Medallion Flow:**
  - **Bronze (`data/bronze/`):** Raw `AEP_hourly.csv`.
  - **Silver (`data/silver/`):** Chronologically sorted, deduplicated hourly `Datetime` index, DST/missing-hour validation.
  - **Gold (`data/gold/`):** Supervised lag matrix (`lag_1..lag_p`), rolling mean/std features, and chronological `train / test` split (strictly no shuffling).

---

## 3. Practical Exercises

### Core Exercise (7 Steps)
Predict next-step consumption $y_{t+1}$ from historical lags of univariate series $y_t$:
1. **Step 1 — Prepare data:** Load from Bronze → conform to Silver (`Datetime` index, sorted chronologically).
2. **Step 2 — Create lag features:** Transform series into supervised lag vectors ($p$ past lags).
3. **Step 3 — Split `X` and `y`:** Separate feature matrix `X` and target vector `y`.
4. **Step 4 — Chronological Train / Test split:** Split strictly by time order (never shuffle).
5. **Step 5 — Train XGBoost Regressor:** Fit `XGBRegressor` on Gold training split.
6. **Step 6 — Predict & Evaluate:** Compute forecasting metrics (`MAE`, `RMSE`, `MAPE`) and plot predictions vs. actuals.
7. **Step 7 — Feature Importance Analysis:** Inspect which lag features contribute most strongly to forecasts.

### Advanced Exercises
1. Add **rolling mean** and **rolling standard deviation** features.
2. Implement **multi-step forecasting** (recursive or direct multi-horizon).
3. Tune hyperparameters using **`TimeSeriesSplit`** cross-validation.
4. Benchmark XGBoost against **Random Forest Regressor** (and Linear Regression baseline).

---

## 4. Required Analysis Questions

1. Compare **XGBoost** vs. **Linear Regression** on hourly energy forecasting.
2. What happens as the number of lag features $p$ increases (bias/variance, runtime, overfitting, missing boundary rows)?
3. When is **XGBoost** more suitable than **ARIMA** (and vice versa)?

---

## 5. Lab Layout

- Code: `labs/lab3_ml_forecasting/src/`
- Tests: `labs/lab3_ml_forecasting/tests/`
- Configs: `labs/lab3_ml_forecasting/configs/`
- Notebooks (analysis/plots only): `labs/lab3_ml_forecasting/notebooks/`
- Docs: `labs/lab3_ml_forecasting/docs/` (`phases/`, `progress/`, `experiments/`, `bugs/`)
- Experiment outputs: `labs/lab3_ml_forecasting/experiments/<experiment>/` (`runs/`, `results/`, `plots/`, `checkpoints/`)
