# Bài tập 6 — Báo cáo đánh giá dữ liệu AirPassengers

- **Purpose**: Báo cáo ngắn theo 7 mục của Bài tập 6, tổng hợp kết quả từ Bài tập 1–5.
- **Author**: QuangManhAI
- **References**: [02_ml_pipeline.ipynb](../notebooks/02_ml_pipeline.ipynb), [01_chapter2_exercises.ipynb](../notebooks/01_chapter2_exercises.ipynb), [Lab2_Chapter2_Exploration.pdf](../../../docs/assignments/Lab2_Chapter2_Exploration.pdf) (trang 15)
- **Created**: 2026-12-23T14:52:59+07:00
- **Last Updated**: 2026-12-23T15:04:49+07:00

---

## 1. Mô tả dataset

AirPassengers ghi tổng số hành khách hàng không quốc tế hằng tháng, đơn vị nghìn người.

- **Thời gian:** 01/1949 đến 12/1960, gồm 144 quan sát đều theo tháng.
- **Loại chuỗi:** một biến (univariate).
- **Giá trị:** từ 104 đến 622, trung bình 280.

![Hình 1](figures/01_rolling.svg)

*Hình 1. Chuỗi gốc với rolling mean (trên) và rolling std (dưới), cửa sổ 12 tháng. Cả mức lẫn độ dao động đều tăng theo thời gian.*

## 2. Kiểm tra ACF/PACF

ACF đo tương quan giữa giá trị hiện tại và giá trị cách đó k tháng. PACF cũng vậy, nhưng đã loại ảnh hưởng của các lag ở giữa. Lag nào vượt dải tin cậy 95% thì có ý nghĩa thống kê.

![Hình 2](figures/02_acf_pacf.svg)

*Hình 2. ACF giảm chậm và nhô lên ở lag 12, 24, 36; PACF có đỉnh ở lag 1 và lag 13. Vùng tô trên hình ACF rộng dần theo lag (công thức Bartlett), nên khác với ngưỡng cố định ±0.163 dùng để đếm bên dưới.*

- **Tự tương quan rất mạnh:** cả 40/40 lag của ACF vượt ngưỡng 95% (±0.163).
- **Có xu hướng:** ACF giảm chậm, từ 0.95 ở lag 1 xuống 0.17 ở lag 40. Đây là dấu hiệu chuỗi không dừng.
- **Có mùa vụ:** ACF nhô lên ở lag 12, 24, 36, ứng với chu kỳ 12 tháng.
- **Lag quan trọng nhất:** lag 1 (ACF = PACF = 0.95), sau đó là lag 12/13 (PACF tại lag 13 = −0.54).

## 3. Kiểm tra white noise

White noise là chuỗi ngẫu nhiên, các giá trị độc lập với nhau, nên quá khứ không giúp gì cho việc dự báo. Kiểm định **Ljung-Box** có giả thuyết H0 là "chuỗi không có tự tương quan": p > 0.05 thì chưa đủ căn cứ bác bỏ (phù hợp với white noise), p < 0.05 thì chuỗi còn cấu trúc.

![Hình 3](figures/03_white_noise_acf.svg)

*Hình 3. ACF/PACF của white noise: gần như mọi lag nằm trong dải 95%, không có mẫu lặp. Rất khác Hình 2.*

So sánh với chuỗi white noise 1000 điểm sinh bằng NumPy:

| | White noise | AirPassengers |
| :--- | ---: | ---: |
| Số lag nằm trong dải 95% | 97.5% | 0% |
| \|ACF\| lớn nhất (lag 1–40) | 0.09 | 0.95 |
| Ljung-Box p (lag 40) | 0.56 | ≈ 0 |

AirPassengers **không phải white noise**. Chuỗi có cấu trúc, nên có thể khai thác để dự báo.

## 4. Phân rã chuỗi

Dùng dạng nhân (multiplicative) vì biên độ mùa vụ tăng theo mức của chuỗi. So sánh hai phương pháp, chu kỳ 12:

- **Classical:** lấy trend bằng trung bình trượt, giữ hệ số mùa vụ cố định cho mọi năm, và mất trend ở 6 tháng đầu và 6 tháng cuối.
- **STL:** lấy trend và mùa vụ bằng hồi quy cục bộ (LOESS), cho phép mùa vụ thay đổi dần theo năm và ít bị outlier ảnh hưởng. STL vốn là dạng cộng, nên được áp lên log(y) rồi đổi ngược lại để có dạng nhân.

![Hình 4](figures/04_stl.svg)

*Hình 4. Phân rã STL thành bốn thành phần: Observed, Trend, Seasonal, Residual. Seasonal và Residual là hệ số quanh 1.*

| | STL | Classical |
| :--- | ---: | ---: |
| Độ mạnh xu hướng (tối đa 1) | 0.996 | 0.993 |
| Độ mạnh mùa vụ (tối đa 1) | 0.959 | 0.934 |

- **Xu hướng tăng mạnh:** trend STL đi từ khoảng 121 lên 489, gấp hơn 4 lần.
- **Mùa vụ mạnh:** ở năm đầu tiên, tháng 7 cao hơn trend khoảng 18–23%, tháng 11 thấp hơn khoảng 20%.
- **Residual chưa phải white noise:** giá trị nhỏ (lệch tối đa khoảng 12%), nhưng Ljung-Box cho p ≈ 0, tức vẫn còn tự tương quan ngắn hạn.

## 5. Vấn đề chất lượng dữ liệu

Dữ liệu gốc không có giá trị thiếu, và rolling, z-score, IQR toàn cục đều không gắn cờ điểm nào. Z-score trên residual STL nhạy hơn, gắn cờ 5 tháng, nhưng các tháng này chỉ lệch tối đa khoảng 12% và không có dấu hiệu là lỗi ghi số liệu, nên được giữ nguyên.

Vì dữ liệu gần như sạch, lỗi được **giả lập** để so sánh các cách xử lý.

### 5.1 Giá trị thiếu

Xoá 12 tháng (8 tháng rời rạc và một khoảng 4 tháng liên tiếp), rồi điền lại bằng hai cách. Forward-fill lặp lại giá trị gần nhất trước đó, còn interpolation nối thẳng hai đầu khoảng trống.

| Phương pháp | MAE | Sai số lớn nhất |
| :--- | ---: | ---: |
| Forward-fill | 29.2 | 96.0 |
| **Interpolation** | **14.2** | **29.8** |

![Hình 5](figures/05_missing.svg)

*Hình 5. Giá trị thật bị ẩn (vòng tròn rỗng) so với giá trị được điền. Interpolation gần giá trị thật hơn, nhưng vẫn không tái hiện được dao động mùa vụ trong khoảng trống dài.*

### 5.2 Outlier

Chèn 3 điểm bất thường (07/1951, 02/1956, 01/1959) rồi xem mỗi phương pháp bắt được bao nhiêu:

| Phương pháp | Bắt đúng | Báo nhầm |
| :--- | ---: | ---: |
| Z-score toàn cục | 0/3 | 0 |
| IQR toàn cục | 0/3 | 0 |
| Rolling mean ± 2.5·std | 1/3 | 0 |
| IQR trên residual STL | 3/3 | 13 |
| **Z-score trên residual STL** | **3/3** | **0** |

Z-score và IQR toàn cục thất bại vì xu hướng làm giá trị trải rất rộng: một điểm sai của năm 1951 vẫn nằm trong khoảng bình thường của cả 12 năm. Residual đã loại xu hướng và mùa vụ, nên điểm sai mới lộ ra.

![Hình 6](figures/06_outliers.svg)

*Hình 6. Trên: các điểm bị mỗi phương pháp gắn cờ. Dưới: chuỗi sau khi xử lý, gần trùng với chuỗi thật.*

Sau khi thay 3 outlier bằng nội suy, MAE tại các điểm đó giảm từ 146.0 xuống 18.4.

## 6. Ý nghĩa trực quan hoá

![Hình 7](figures/07_heatmap.svg)

*Hình 7. Heatmap năm × tháng. Cột tháng 7–8 đậm nhất ở mỗi năm, và màu đậm dần từ trên xuống theo xu hướng tăng.*

| Biểu đồ | Cho thấy điều gì |
| :--- | :--- |
| Line chart | Xu hướng tăng và đỉnh lặp lại hằng năm |
| Rolling mean và std | Mức tăng từ 127 lên 476, độ dao động từ 14 lên 78, nên chọn dạng nhân hoặc lấy log |
| Seasonal plot, heatmap | Mùa vụ ổn định: cao nhất tháng 7–8 (trung bình 351), thấp nhất tháng 11 (233) |
| Trước và sau xử lý | Forward-fill tạo các bậc phẳng, interpolation bám xu hướng tốt hơn |

Nhờ trực quan hoá, ta chọn được dạng phân rã, phép biến đổi và cách làm sạch phù hợp trước khi mô hình hoá.

## 7. Kết luận: dữ liệu có phù hợp để dự báo không?

**Có.** Dữ liệu sạch và đều, xu hướng và mùa vụ rõ ràng, ổn định, tự tương quan mạnh và khác hẳn white noise.

Hai điểm cần lưu ý khi dự báo:

- **Chuỗi không dừng:** cần lấy log và sai phân trước, hoặc dùng mô hình xử lý được xu hướng và mùa vụ như SARIMA hay Holt-Winters.
- **Chuỗi ngắn:** chỉ có 144 điểm (12 chu kỳ), nên mô hình nhiều tham số dễ bị overfit.
