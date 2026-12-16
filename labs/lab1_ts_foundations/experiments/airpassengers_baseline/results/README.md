# airpassengers_baseline/results — Metrics Index & Descriptions

- **Motivation/Background**: Kết quả Lab 1 cần có ngữ cảnh 5W1H để người đọc sau hiểu và chạy lại được.
- **Purpose**: Mô tả từng file kết quả do `run_pipeline.py` sinh ra cho thí nghiệm AirPassengers.
- **Overview Pipeline**: `python -m labs.lab1_ts_foundations.src.run_pipeline` ghi đè các file ở đây (đầu ra tất định). Mỗi lần chạy còn lưu `config.yaml`, `run.log` và `summary.json` vào `../runs/<YYYYMMDD_HHMMSS>_airpassengers_baseline/`.
- **Detailed Plan**: một bảng liệt kê các file.
- **References**: [RESULTS_REPORTING.md](../../../../../agents/rules/RESULTS_REPORTING.md), [EXP_01 report](../../../docs/experiments/EXP_01_AIRPASSENGERS_BASELINE.md).
- **Created**: 2026-12-16T20:16:00+07:00
- **Last Updated**: 2026-12-16T20:16:00+07:00

---

| File | 5W1H description |
| :--- | :--- |
| `airpassengers_baseline.json` | **What**: Bronze schema + SHA-256, timestamp audit, Silver quality counts, ADF/KPSS for 5 transforms, Gold columns, split, test metrics, backtest rows. **Why**: one machine-readable record of Lab 1. **When**: 2026-12-16 (deterministic, no random seed). **Where**: this folder; copy in `../runs/*/summary.json`. **Who**: QuangManhAI. **How**: `run_pipeline.py` with `configs/config_airpassengers.yaml`. |
| `test_metrics.csv` | **What**: MAE/RMSE/MAPE/SMAPE/MASE (m=12) of Naive, Seasonal naive and Linear regression (log, lag features) on the last 26 months. **Why**: baseline to beat in Labs 2–4. **When/Who/Where**: as above. **How**: one-step-ahead forecasts, chronological 80/20 split, no shuffle. |
| `backtest_metrics.csv` | **What**: per-fold metrics for Seasonal naive and Linear regression. **Why**: check that the test result is stable across years. **When/Who/Where**: as above. **How**: expanding-window rolling origin, 4 folds × 12 months (1957–1960). |
