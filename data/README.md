# Data Composition — Medallion Architecture (`data/`)

| Field | Value |
| :--- | :--- |
| **Document Type** | Medallion Data Architecture & Governance Specification |
| **Status** | Active Specification |
| **Owner** | Time Series Team |
| **Scope** | Repository-Wide Data Lakehouse (`bronze/`, `silver/`, `gold/`) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [docs/DEFINE.md](../docs/DEFINE.md), [docs/DESIGN.md](../docs/DESIGN.md), [agents/rules/MD_CONVENTION.md](../agents/rules/MD_CONVENTION.md) |

---

## 1. Medallion Data Layers

All datasets in this repository follow the 3-tier **Medallion Architecture** (`bronze → silver → gold`). Raw and derived data files remain local (excluded from Git via [`.gitignore`](../.gitignore)), while directory structure and schema contracts remain tracked.

```mermaid
flowchart LR
    B["data/bronze/\n(Immutable Raw Ingestion)"]
    S["data/silver/\n(Cleaned, UTC/ISO, Resampled)"]
    G["data/gold/\n(Feature-Engineered, Chronological Splits)"]
    LABS["labs/lab{1..4}_*/\n(Exploration, ML, DL Pipelines)"]

    B -->|"dedupe, tz-normalize, impute, outlier-handle"| S
    S -->|"lag/rolling/calendar features, fit-on-train scaler"| G
    G --> LABS
    S -->|"ACF/PACF, STL decomposition, EDA"| LABS
```

| Layer | Folder | Purpose & Guarantees | Allowed Operations |
| :--- | :--- | :--- | :--- |
| **Bronze** | `data/bronze/` | **Immutable raw landing zone.** Preserves original downloaded files verbatim (no edits, no dropped rows). | Download/ingest raw `.csv`, `.parquet`, `.h5`, `.npz` files with provenance metadata. |
| **Silver** | `data/silver/` | **Cleaned & conformed time series.** Standardized ISO-8601/UTC timestamps, deduplicated timestamps, regular frequency resampling, missing value handling (`ffill` / interpolation), and documented outlier treatment. | Schema validation, `tz_localize`/`tz_convert`, `resample()`, deduplication, imputation, outlier handling. |
| **Gold** | `data/gold/` | **Model-ready & feature-engineered datasets.** Lag windows (`lag-1..L`), rolling stats (`mean`, `std`), calendar features, trend diffs, and chronologically split `train / val / test` tables or 3D tensors. | Supervised framing (`X, y`), **strictly chronological splits (no shuffle)**, scalers fit **only on train split**. |

---

## 2. Dataset-to-Lab Mapping

| Dataset | Source / Reference | Target Lab(s) | Bronze File(s) | Silver Conformance | Gold Features / Framing |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AirPassengers** | Monthly airline passengers | Lab 1, Lab 2 | `AirPassengers.csv` | Monthly `MS` index, no missing | Lag/seasonal decomposition diagnostics |
| **Daily Min Temperatures** | Melbourne daily min temp | Lab 1, Lab 2 | `Daily-Min-Temperatures.csv` | Daily `D` index, missing/outlier checks | Stationarity & rolling features |
| **Hourly Energy Consumption (PJM)** | Kaggle (`AEP_hourly.csv`, MW) | Lab 3 | `AEP_hourly.csv` | Hourly `h` index, DST/duplicate resolution | Lag features ($p$), rolling mean/std, chronological train/test |
| **Electricity Load + Weather** | UCI Electricity Load + Weather | Lab 4 | `electricity_load_weather.csv` | Hourly `h` index, aligned `load, temp, humidity, wind_speed` | 24h lag window ($X_{t-24:t} \Rightarrow \text{load}_{t+1}$), 6h/24h rolling + trend (XGBoost), `StandardScaler` fit on 70% train (70/15/15 split) |
| **METR-LA / PEMS-BAY** *(Advanced)* | California Highway Sensors (DCRNN) | Lab 4 (Adv.) | `metr-la.h5` / `pems-bay.h5` | 5-min regular intervals across 207 sensors | Multi-horizon $[X_{t-12},\dots,X_t] \Rightarrow X_{t+3}, X_{t+6}, X_{t+12}$ |

---

## 3. Data Integrity & Anti-Leakage Rules

1. **Never modify `data/bronze/` in place.** Write all transformations to `data/silver/` or `data/gold/`.
2. **Never shuffle time series splits.** All splits MUST be strictly chronological (e.g., 80/20 in Lab 3; 70/15/15 train/val/test in Lab 4; `TimeSeriesSplit` or walk-forward validation for tuning/backtesting).
3. **Zero Future Leakage in Scaling & Rolling Features:** Fit `StandardScaler` / `MinMaxScaler` exclusively on the `train` split before transforming `val` and `test`. Ensure rolling/lag features at time $t$ only read indices $\le t$.
4. **Naming Convention:** Prefer `<dataset>_<layer>.parquet` or `<dataset>_<layer>_<freq>.csv` (e.g., `aep_hourly_silver.parquet`, `elec_weather_gold_train.parquet`).
