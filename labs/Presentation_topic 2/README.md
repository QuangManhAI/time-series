# Presentation topic 2 — Các phương pháp dự báo thống kê: Từ Naive đến ARIMA và SARIMA

Slide trình chiếu dạng HTML: một file tự chứa (biểu đồ PNG và font nhúng sẵn, mở offline được). Toàn bộ dữ liệu là doanh số thật của một cửa hàng; mọi biểu đồ sinh bằng matplotlib.


## Nội dung

| Phần | Dữ liệu | Code | Kết quả |
| :--- | :--- | :--- | :--- |
| Backtest (6 phương pháp thống kê + XGBoost) | `data/tpc-data/DSR_- 08.2026.xlsx`, tab `Sales data` (nội bộ, gitignored) | `src/sales_forecast.py`, `notebooks/01_sales_forecasting.ipynb` (5 mục theo CRISP-DM: Business Understanding, Data Understanding, Data Preparation, Modeling, Evaluation; độ quan trọng đặc trưng, thử bỏ biến ngày lễ) | `experiments/sales_daily/results/` (`backtest.json`, `eda.json`; chỉ số, không có VND) |
| Biểu đồ | output của notebook | `build_slides.py` lấy ảnh PNG từ các cell trong `notebooks/01_sales_forecasting.ipynb` có metadata `slide_figs` (phải chạy notebook trước) | `slides/figures/*.png` (chỉ số, không có VND) |
| Số cho slide công thức | như backtest | `src/explain_models.py` | `explain.json` (chỉ số, không có VND) |
| Slide | `backtest.json` + `eda.json` + `explain.json` + `slides/figures/` | `src/build_slides.py` + `slides/template.html` | `slides/index.html` |

## Cấu trúc slide (40 slide, theo CRISP-DM)

| Phần | CRISP-DM | Slide | Nội dung |
| :--- | :--- | :--- | :--- |
| I. Đặt vấn đề | Business Understanding | 3–5 | Tab Sales data có những cột gì; Forecast Sales hiện tại = BP Target, khuôn tuần cố định, lệch > 20% ở ~28% số ngày; liên hệ với giờ công và %COL; mục tiêu dự án |
| | Data Understanding | 6–8 | Doanh số ngày + boxplot theo thứ; ACF/PACF chuỗi gốc (tìm chu kỳ m = 7); phân rã STL với m = 7 (toàn chuỗi và phóng to tháng 09/2025) |
| | Data Preparation | 9–13 | 5 bước, mỗi bước một slide: ô của bước đó sáng lên, bên dưới là code Python và output (bước 5 kèm biểu đồ) lấy thẳng từ ô code tương ứng trong notebook (metadata `slide_code`) |
| II. Khái niệm và phương pháp | Modeling | 14–29 | Mỗi phương pháp có slide **công thức** (15, 17, 19, 20, 22, 26, 28: từng số hạng, giá trị thật khi dự báo 01/08/2026, trọng số của 28 ngày trước) rồi mới đến slide **biểu đồ dự báo cả tháng**. Bản đồ 4 họ; Naive, Seasonal Naive, SES/Holt-Winters, ARIMA (đọc ACF/PACF sau d = 1), đọc ACF/PACF ra SARIMA(1,0,1)(0,1,1)₇, SARIMA, XGBoost. Mỗi phương pháp: công thức (ARIMA/SARIMA theo ký hiệu của `slides/chapter3_part1.pdf`) và code Python ngay bên dưới |
| III. Ví dụ minh hoạ | Evaluation | 30–36 | Bốn chỉ số MSE, MAE, MAPE, R² và tiêu chí; bảng 4 chỉ số × 7 mô hình; bảng nhiệt MAPE, T5 so với T8, XGBoost có/không biến lễ, sơ đồ vòng CRISP-DM (kèm kết quả so với kế hoạch của cửa hàng), vì sao baseline hữu ích |
| IV. Ưu điểm, hạn chế và cách chọn | | 37–39 | Bảng ưu/nhược, quy trình chọn 4 bước, 4 điều mang về |
| V. Câu hỏi thảo luận | | 40 | 4 câu hỏi (gợi ý trả lời trong ghi chú, phím N) |

Góc trên bên phải mỗi slide từ 03 đến 36 có thanh 5 bước CRISP-DM, bước đang trình bày được tô đen. Notebook cũng chia đúng 5 mục theo 5 bước này.

Màu: vàng = baseline, xanh lá = làm trơn mũ, xanh dương = họ ARIMA, đỏ = học máy (XGBoost), đen = thực tế.

## Chạy lại (dùng `.venv` ở gốc repo)

```bash
.venv/bin/pip install pandas numpy openpyxl statsmodels matplotlib xgboost scikit-learn   # một lần
.venv/bin/python "labs/Presentation_topic 2/src/sales_forecast.py"
.venv/bin/jupyter nbconvert --to notebook --execute --inplace "labs/Presentation_topic 2/notebooks/01_sales_forecasting.ipynb"
.venv/bin/python "labs/Presentation_topic 2/src/explain_models.py"
.venv/bin/python "labs/Presentation_topic 2/src/build_slides.py"
open "labs/Presentation_topic 2/slides/index.html"
```

Sửa chữ trong `slides/template.html` rồi chạy lại `build_slides.py`; đừng sửa trực tiếp `slides/index.html`.

## Trình chiếu

| Phím | Tác dụng |
| :--- | :--- |
| → / Space / Enter / click nửa phải | Slide tiếp |
| ← / Backspace / click phần ba trái | Slide trước |
| F | Toàn màn hình |
| N | Bật/tắt ghi chú người trình bày |
| Home / End | Slide đầu / cuối |

Xuất PDF: mở trong Chrome, Print (Cmd+P), lưu PDF, bỏ margin, bật "Background graphics".
