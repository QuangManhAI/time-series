# Lab 4 — Multivariate Time Series Forecasting (`lab4_multivariate_forecasting`)

| Field | Value |
| :--- | :--- |
| **Document Type** | Lab Track Specification |
| **Status** | Active Specification |
| **Owner** | Time Series Team |
| **Scope** | Lab 4 Track (`labs/lab4_multivariate_forecasting/`) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [Lab4_Multivariate_Forecasting.pdf](../../docs/assignments/Lab4_Multivariate_Forecasting.pdf), [data/README.md](../../data/README.md), [docs/DEFINE.md](../../docs/DEFINE.md), [docs/DESIGN.md](../../docs/DESIGN.md) |

---

## 1. Objectives

- Model **multivariate time series** combining electricity load and exogenous weather variables.
- Implement, backtest, and benchmark three distinct model families:
  1. **VAR** (Statistical Baseline)
  2. **XGBoost** (Machine Learning)
  3. **LSTM** (Deep Learning)
- Evaluate all models under consistent **RMSE**, **MAE**, and **MAPE** metrics using **Walk-forward Validation**.

---

## 2. Dataset, Problem Formulation & Medallion Mapping

- **Primary Dataset:** **Electricity Load Diagrams Dataset (UCI)** + Weather variables:
  $$X_t = [\text{load}_t,\ \text{temp}_t,\ \text{humidity}_t,\ \text{wind}_t]$$
- **Forecasting Objective:** Use the most recent **24-hour** history window to predict next-step electricity load:
  $$X_{t-24:t} \Rightarrow \text{load}_{t+1}$$
- **Medallion Flow:**
  - **Bronze (`data/bronze/`):** Raw electricity load + weather records (and optional `METR-LA` / `PEMS-BAY` for advanced task).
  - **Silver (`data/silver/`):** Aligned hourly timestamps, missing values/outliers handled, daily/weekly seasonality verified.
  - **Gold (`data/gold/`):**
    - Strictly chronological split (**70% Train / 15% Validation / 15% Test**, no shuffle).
    - `StandardScaler` fit **only on Train** and applied to Val/Test (prevents scale bias & aids LSTM convergence).
    - **Lag Window ($L = 24$):** $[\text{load}_{t-1}..\text{load}_{t-24}, \text{temp}_{t-1}..\text{temp}_{t-24}, \text{humidity}_{t-1}..\text{wind}_{t-24}]$.
    - **Rolling Features (XGBoost only):** 6h rolling mean, 24h rolling std, load trend ($\text{load}_t - \text{load}_{t-24}$).
    - **3D Tensor (LSTM):** `(batch_samples, 24, 4)`.

---

## 3. Practical Workflow & Models

1. **Data Understanding:** Inspect missing values, outliers, daily/weekly seasonality; plot `load` over time, `load` vs. `temperature`, and correlation matrix.
2. **Preprocessing:** Standardize via `StandardScaler` (fit on train) and split chronologically 70% / 15% / 15%.
3. **Model 1 — VAR (Statistical Baseline):**
   - Run **ADF stationarity test**; apply differencing if non-stationary.
   - Select lag order $p$ via **AIC / BIC**.
   - Train $X_t = \sum_{i=1}^p A_i X_{t-i} + \varepsilon_t$; evaluate strictly on the `load` column.
4. **Model 2 — XGBoost (Machine Learning):**
   - Flatten 24h lag window + rolling features to predict $y_t = \text{load}_{t+1}$.
   - Tune `max_depth`, `n_estimators` with **early stopping** on the validation set.
5. **Model 3 — LSTM (Deep Learning):**
   - Input `(batch_samples, 24, 4)` → `LSTM(64) → LSTM(32) → Dense(1)`.
   - Loss: `MSE`, Optimizer: `Adam` (with validation monitoring & checkpointing).
6. **Walk-forward Backtesting & Comparison:**
   - Apply walk-forward validation (`Train → predict t+1 → append → predict t+2 → ...`) across all 3 models and compare `RMSE`, `MAE`, `MAPE`.
7. **Advanced Exercise — Traffic Forecasting (`METR-LA` or `PEMS-BAY`):**
   - 207 California highway sensors at 5-min intervals ($X_t = [\text{speed}_1, \dots, \text{speed}_{207}]$).
   - Multi-horizon forecasting: $[X_{t-12}, \dots, X_t] \Rightarrow X_{t+3}, X_{t+6}, X_{t+12}$ (15, 30, 60 min ahead), referencing the DCRNN benchmark.

---

## 4. Required Analysis Questions

1. Which weather variable has the strongest influence on electricity load?
2. When does **VAR** fail?
3. What information does **XGBoost** learn from the weather features?
4. Which cycles (daily, weekly) does the **LSTM** capture?
5. Does the **LSTM** suffer from overfitting (and how did validation loss behave)?
6. What are the key differences between **Machine Learning (XGBoost)** and **Deep Learning (LSTM)** on this multivariate task?

---

## 5. Lab Layout

- Code: `labs/lab4_multivariate_forecasting/src/`
- Tests: `labs/lab4_multivariate_forecasting/tests/`
- Configs: `labs/lab4_multivariate_forecasting/configs/`
- Notebooks (analysis/plots only): `labs/lab4_multivariate_forecasting/notebooks/`
- Docs: `labs/lab4_multivariate_forecasting/docs/` (`phases/`, `progress/`, `experiments/`, `bugs/`)
- Experiment outputs: `labs/lab4_multivariate_forecasting/experiments/<experiment>/` (`runs/`, `results/`, `plots/`, `checkpoints/`)
