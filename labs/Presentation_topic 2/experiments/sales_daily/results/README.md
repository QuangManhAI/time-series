# sales_daily/results — Metrics Index & Descriptions

| File | 5W1H description |
| :--- | :--- |
| `backtest.json` | **What**: chuỗi doanh số dạng chỉ số (TB ngày 2025 = 100), mùa vụ theo thứ, dự báo và MSE/MAE/MAPE/R²/MASE/lệch tổng tháng của 6 phương pháp cho 6 tháng test. **Why**: ví dụ thực tế cho Presentation topic 2. **When**: 2026-12-15, statsmodels 0.14.6. **Where**: `labs/Presentation_topic 2/experiments/sales_daily/results/`. **Who**: nhóm trình bày topic 2. **How**: rolling origin theo tháng 03–08/2026, học trên mọi ngày trước tháng test, dự báo cả tháng một lần (`src/sales_forecast.py`). Không lưu số VND. |
| `backtest_by_month.csv` | **What**: MSE, MAE (trên chỉ số), MAPE, R², MASE, lệch tổng tháng theo (tháng, phương pháp). "Store forecast" là cột Forecast Sales trong file gốc, trùng BP Target, chỉ để tham khảo. |
| `backtest_summary.csv` | **What**: MSE, MAE, MAPE, R² và MASE trung bình 6 tháng theo phương pháp. |
