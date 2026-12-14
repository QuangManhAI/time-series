# Lab 2 — Time Series Exploration, White Noise & Decomposition (`lab2_ts_exploration`)

| Field | Value |
| :--- | :--- |
| **Document Type** | Lab Track Specification |
| **Status** | Active Specification |
| **Owner** | Time Series Team |
| **Scope** | Lab 2 Track (`labs/lab2_ts_exploration/`) |
| **Created** | 2026-12-14T21:55:00+07:00 |
| **Last Updated** | 2026-12-14T21:55:00+07:00 |
| **Reference** | [Lab2_Chapter2_Exploration.pdf](../../docs/assignments/Lab2_Chapter2_Exploration.pdf), [data/README.md](../../data/README.md), [docs/DEFINE.md](../../docs/DEFINE.md), [docs/DESIGN.md](../../docs/DESIGN.md) |

---

## 1. Objectives

- Understand and compute **Autocorrelation (ACF)** and **Partial Autocorrelation (PACF)** to identify trend, seasonality, and AR/MA lags.
- Recognize **White Noise** ($y_t \sim \mathcal{N}(0, \sigma^2)$) and understand its role in forecastability and residual diagnostics.
- Perform **Time-Series Decomposition** (**Additive** $Y_t = T_t + S_t + R_t$ vs. **Multiplicative** $Y_t = T_t \times S_t \times R_t$, STL / classical).
- Diagnose and remediate **Time Series data quality issues** (missing values, outliers, noise, non-stationarity, irregular intervals, latency, drift, duplicate timestamps, scaling, edge effects, timezone/DST).
- Execute in-depth Time Series visualization and write a concise data suitability report.

---

## 2. Datasets & Medallion Mapping

- **Suggested Datasets:** `AirPassengers.csv`, `Daily-Min-Temperatures.csv`, or any daily time series.
- **Medallion Flow:**
  - **Bronze (`data/bronze/`):** Unmodified `AirPassengers.csv` / `Daily-Min-Temperatures.csv`.
  - **Silver (`data/silver/`):** Missing-value imputed (`ffill` vs. interpolation), outlier-checked, and regular-frequency conformed series.
  - **Gold (`data/gold/`):** Rolling statistics (`window=12`), decomposed components (`trend`, `seasonal`, `residual`), and diagnostic summary tables.

---

## 3. Practical Exercises (Chapter 2)

1. **Exercise 1 — Compute & Analyze ACF/PACF:**
   - Load and preview dataset (`head`, `info`, initial line plot).
   - Compute ACF and PACF up to **40 lags**.
   - Conclude: Is autocorrelation strong? Are trend/seasonality visible in ACF/PACF? Which lags are most important?
2. **Exercise 2 — White Noise Check:**
   - Generate **1,000 points** of white noise with NumPy.
   - Plot ACF and check whether lags lie inside the **95% confidence interval**.
   - Compare the white noise ACF against the `AirPassengers` ACF.
   - Write a 5-line description summarizing the differences.
3. **Exercise 3 — Time-Series Decomposition:**
   - Select a monthly or quarterly series.
   - Apply **STL** or **classical decomposition** (additive / multiplicative).
   - Plot the 4 components: `Observed`, `Trend`, `Seasonal`, `Residual`.
   - Describe: Is the trend increasing/decreasing? Is seasonality strong or weak? Does the residual resemble white noise?
4. **Exercise 4 — Data Quality Inspection & Cleaning:**
   - Simulate missing values (`NaN`) or use a dataset with missing entries.
   - Inspect missing counts via `isna().sum()`.
   - Impute missing values using **2 methods**: **Forward-fill** and **Interpolation**.
   - Detect outliers via **Rolling mean/variance** and **Z-score** or **IQR**.
   - Plot before vs. after cleaning.
5. **Exercise 5 — Time Series Visualization:**
   - Plot full-series line chart.
   - Plot rolling mean (`window=12`) and rolling standard deviation.
   - Plot monthly seasonal plot (for monthly data).
   - Plot seasonality heatmap (`month × year`).
   - Conclude: Overall trend, prominent seasonal peaks, and anomalies (if any).
6. **Exercise 6 — Short Data Evaluation Report:**
   - Write a report covering: (1) Dataset description, (2) ACF/PACF analysis, (3) White noise check, (4) Series decomposition, (5) Data quality issues, (6) Visualization insights, and (7) Conclusion on forecasting suitability.

---

## 4. End-of-Chapter Review Questions (Câu 1–12)

1. Tự tương quan (autocorrelation) là gì? Nó giúp nhận diện điều gì trong chuỗi thời gian?
2. Sự khác nhau giữa ACF và PACF là gì? Lag quan trọng được hiểu như thế nào?
3. Thế nào là white noise? Làm sao biết một chuỗi có phải white noise?
4. Chuỗi white noise có dùng được để dự báo không? Vì sao?
5. Phân rã chuỗi thời gian gồm những thành phần nào? Mỗi thành phần mang ý nghĩa gì?
6. Phân biệt phân rã cộng và phân rã nhân (additive vs multiplicative).
7. Nêu 3 loại lỗi chất lượng dữ liệu phổ biến trong chuỗi thời gian.
8. Có những cách nào để xử lý missing values trong dữ liệu chuỗi thời gian?
9. Rolling mean được dùng để kiểm tra điều gì trong dữ liệu?
10. Biểu đồ ACF giúp ta nhận biết mùa vụ như thế nào?
11. Khi residual của decomposition giống white noise, điều đó có ý nghĩa gì?
12. Vì sao trực quan hóa dữ liệu là bước quan trọng trong phân tích chuỗi thời gian?

---

## 5. Lab Layout

- Code: `labs/lab2_ts_exploration/src/`
- Tests: `labs/lab2_ts_exploration/tests/`
- Configs: `labs/lab2_ts_exploration/configs/`
- Notebooks (analysis/plots only): `labs/lab2_ts_exploration/notebooks/`
- Docs: `labs/lab2_ts_exploration/docs/` (`phases/`, `progress/`, `experiments/`, `bugs/`)
- Experiment outputs: `labs/lab2_ts_exploration/experiments/<experiment>/` (`runs/`, `results/`, `plots/`, `checkpoints/`)
