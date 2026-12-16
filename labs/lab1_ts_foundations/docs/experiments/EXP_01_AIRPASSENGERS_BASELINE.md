# EXP_01 — AirPassengers: Medallion Pipeline, EDA & Baseline Forecasts (Lab 1)

- **Motivation/Background**: Lab 1 (Chương 1) yêu cầu hiểu cấu trúc chuỗi thời gian, đi qua quy trình khai phá 7 bước và chuẩn bị dữ liệu cho các lab nâng cao. Bộ dữ liệu được chọn là AirPassengers (gợi ý trong đề).
- **Purpose**: Ghi lại cách làm, kết quả và kết luận của Lab 1 trên AirPassengers: Bronze → Silver → Gold, EDA và các baseline dự báo.
- **Overview Pipeline**: `python -m labs.lab1_ts_foundations.src.run_pipeline` (config `configs/config_airpassengers.yaml`) sinh dữ liệu Silver/Gold, 13 biểu đồ, bảng metric và JSON tổng hợp. Notebook `notebooks/01_airpassengers_foundations.ipynb` trình bày lại toàn bộ bằng tiếng Việt.
- **Detailed Plan**: §1 Setup; §2 Data quality (Bài 1); §3 Structure & visualization (Bài 2); §4 Features & baselines (Bài 3); §5 Conclusions; §6 Reproduce.
- **References**: pandas 2.3.3, numpy 2.0.2, statsmodels 0.14.6, scikit-learn 1.6.1, matplotlib 3.9.4; [Lab1 PDF](../../../../docs/assignments/Lab1_Chapter1_Overview.pdf), [Lab 1 README](../../README.md), [data/README.md](../../../../data/README.md), [RESULTS_REPORTING.md](../../../../agents/rules/RESULTS_REPORTING.md).
- **Created**: 2026-12-16T20:16:00+07:00
- **Last Updated**: 2026-12-16T20:16:00+07:00

---

## Table of Contents

- [1. Setup](#1-setup)
- [2. Data Quality — Bronze → Silver (Bài 1)](#2-data-quality--bronze--silver-bài-1)
- [3. Structure & Visualization (Bài 2)](#3-structure--visualization-bài-2)
- [4. Features & Baselines — Silver → Gold (Bài 3)](#4-features--baselines--silver--gold-bài-3)
- [5. Conclusions](#5-conclusions)
- [6. Reproduce](#6-reproduce)

---

## 1. Setup

| Item | Value |
| :--- | :--- |
| Dataset | AirPassengers, số hành khách hàng tháng (nghìn người), 1949-01 → 1960-12, 144 điểm |
| Source | `https://raw.githubusercontent.com/jbrownlee/Datasets/master/airline-passengers.csv` |
| Bronze | `data/bronze/AirPassengers.csv`, SHA-256 `8cb51be753a718d9be5d76d7e238cc224792754676adc21faa59e954b0201621` |
| Silver | `data/silver/airpassengers_silver_monthly.csv` (ISO-8601 UTC, `MS`, có cờ chất lượng) |
| Gold | `data/gold/airpassengers_gold_monthly.csv` (132 dòng × 24 cột, 1950-01 → 1960-12) |
| Split | 80/20 theo thời gian: train 1950-01 → 1958-10 (106), test 1958-11 → 1960-12 (26) |
| Environment | macOS, `.venv` Python 3.9.6 (lưu ý: `pyproject.toml` yêu cầu ≥ 3.11) |

## 2. Data Quality — Bronze → Silver (Bài 1)

| Check | Result |
| :--- | :--- |
| Timestamp tăng dần | ✅ |
| Timestamp trùng | 0 |
| Khoảng thiếu so với `MS` | 0 (`inferred_freq = MS`) |
| Ô trống / imputed | 0 |
| Outlier (IQR k=1.5 / rolling z > 3, cửa sổ 12) | 0 / 0 |

Kiểm định tính dừng (ADF H0 = không dừng; KPSS H0 = dừng; α = 0.05):

| Chuỗi | ADF p | KPSS p | Dừng? |
| :--- | ---: | ---: | :---: |
| raw | 0.992 | 0.010 | ❌ |
| log | 0.422 | 0.010 | ❌ |
| diff(1) of log | 0.071 | ≥ 0.100 | ❌ |
| diff(12) of log | 0.072 | ≥ 0.100 | ❌ |
| diff(1)+diff(12) of log | 0.0002 | ≥ 0.100 | ✅ |

## 3. Structure & Visualization (Bài 2)

Biểu đồ nằm ở `experiments/airpassengers_baseline/plots/` (01–13): line, bar, area, YoY, waterfall, phân rã multiplicative/additive, ACF/PACF (gốc và sau sai phân), heatmap năm × tháng, boxplot theo tháng, các phép biến đổi, dự báo trên tập test.

- **Trend**: tăng đều; rolling mean 12 tháng đi từ 126.7 lên 476.2. Tổng năm tăng từ 1 520 lên 5 714 (×3.8), không năm nào giảm.
- **Seasonality**: chu kỳ 12 tháng, dạng **multiplicative**. Hệ số mùa vụ thấp nhất 0.80 (tháng 11), cao nhất 1.23 (tháng 7) và 1.22 (tháng 8). Residual multiplicative nằm trong [0.89, 1.09]. Phân rã additive để lại residual hình phễu (−44 → +61).
- **Cyclic**: mức tăng năm chậm lại ở 1954 (+167) và 1958 (+151).
- **ACF/PACF**: ACF chuỗi gốc giảm chậm (0.76 ở lag 12, 0.17 ở lag 40). PACF có đỉnh 0.95 ở lag 1 và −0.54 ở lag 13. Sau log + diff(1) + diff(12) chỉ còn spike ở lag 1 và lag 12, gợi ý SARIMA(0,1,1)(0,1,1)₁₂.

## 4. Features & Baselines — Silver → Gold (Bài 3)

Đặc trưng: `lag_{1,2,3,12}`, `roll_{mean,std,min,max}_{3,6,12}` (tính trên chuỗi đã shift(1)), `year, quarter, month, week, month_sin, month_cos, holiday_flag` (tháng 12). `hour`/`day` là hằng số nên bị loại tự động. Unit test `test_no_future_leakage_when_future_changes` chứng minh feature tại t không thay đổi khi dữ liệu sau t thay đổi.

**Test 26 tháng, dự báo one-step-ahead** (`results/test_metrics.csv`):

| Model | MAE | RMSE | MAPE % | SMAPE % | MASE |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Naive (t-1) | 43.73 | 50.95 | 9.90 | 9.84 | 1.51 |
| Seasonal naive (t-12) | 44.15 | 48.04 | 9.79 | 10.38 | 1.52 |
| **Linear regression (log, lag features)** | **16.73** | **22.03** | **3.93** | **3.88** | **0.58** |

**Backtest expanding window, 4 fold × 12 tháng (1957–1960)** (`results/backtest_metrics.csv`), giá trị trung bình:

| Model | MAE | RMSE | MAPE % | SMAPE % | MASE |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Seasonal naive (t-12) | 36.98 | 39.61 | 8.74 | 9.23 | 1.17 |
| Linear regression (log, lag features) | 16.36 | 20.02 | 4.02 | 3.98 | 0.51 |

## 5. Conclusions

1. Dữ liệu sạch (không trùng, không thiếu, không outlier), đều theo tháng và **phù hợp để dự báo**. Hạn chế lớn nhất là ngắn: chỉ 12 chu kỳ mùa vụ.
2. Chuỗi có trend mạnh và mùa vụ nhân 12 tháng. Cần **log + diff(1) + diff(12)** để chuỗi dừng.
3. Linear Regression với đặc trưng lag trên log(y) đạt MAPE ≈ 3.9% (test) và ≈ 4.0% (backtest), tốt hơn hẳn naive/seasonal naive (MASE ≈ 0.5–0.6 so với > 1). Đây là mốc mà ARIMA/ML/DL ở các lab sau cần vượt qua.
4. LR one-step-ahead dùng giá trị thật ở các lag, nên con số này **không** áp dụng được cho dự báo nhiều bước (multi-step).

## 6. Reproduce

```bash
.venv/bin/python -m labs.lab1_ts_foundations.src.run_pipeline   # data + plots + metrics
.venv/bin/python -m pytest labs/lab1_ts_foundations -q           # 26 lab tests
.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    labs/lab1_ts_foundations/notebooks/01_airpassengers_foundations.ipynb
```
