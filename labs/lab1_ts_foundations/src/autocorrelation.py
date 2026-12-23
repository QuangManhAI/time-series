"""Bài 1 và 2: ACF, PACF, white noise và kiểm định Ljung-Box.

Ký hiệu: y_t là giá trị tại thời điểm t, ȳ là trung bình, n là số quan sát, k là độ trễ (lag).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf, pacf


def acf_pacf_table(series: pd.Series, nlags: int = 40) -> pd.DataFrame:
    """Bảng ACF, PACF từ lag 1 đến ``nlags``, kèm cờ cho biết lag có ý nghĩa thống kê không.

    ACF, tương quan giữa chuỗi và chính nó lùi k bước:

        r_k = Σ_{t=k+1..n} (y_t - ȳ)(y_{t-k} - ȳ) / Σ_{t=1..n} (y_t - ȳ)²

    PACF, tương quan giữa y_t và y_{t-k} sau khi loại ảnh hưởng của các lag ở giữa. Nó là
    hệ số φ_kk trong mô hình hồi quy

        y_t = c + φ_k1·y_{t-1} + ... + φ_kk·y_{t-k} + e_t

    ước lượng bằng hệ phương trình Yule-Walker (``method="ywm"``).

    Ngưỡng 95%: nếu chuỗi là white noise thì r_k xấp xỉ N(0, 1/n), nên

        |r_k| > 1.96 / √n   →   lag k có ý nghĩa

    Ngưỡng được lưu trong ``table.attrs["bound_95"]``. Lag 0 bị bỏ vì luôn bằng 1.
    """
    s = series.dropna()
    bound = 1.96 / np.sqrt(len(s))  # 1.96 = phân vị 97.5% của N(0, 1)
    table = pd.DataFrame(
        {"acf": acf(s, nlags=nlags), "pacf": pacf(s, nlags=nlags, method="ywm")},
        index=pd.RangeIndex(0, nlags + 1, name="lag"),
    )
    table["acf_significant"] = table["acf"].abs() > bound
    table["pacf_significant"] = table["pacf"].abs() > bound
    table.attrs["bound_95"] = bound
    return table.iloc[1:]  # bỏ lag 0


def generate_white_noise(n: int = 1000, sigma: float = 1.0, seed: int = 42) -> pd.Series:
    """Sinh white noise: y_t ~ N(0, σ²), các giá trị độc lập và cùng phân phối.

    Tính chất: trung bình 0, phương sai không đổi, tự tương quan bằng 0 ở mọi lag k ≥ 1.
    Cố định ``seed`` để lần nào chạy cũng ra cùng một chuỗi.
    """
    rng = np.random.default_rng(seed)
    return pd.Series(rng.normal(0.0, sigma, n), name="white_noise")


def ljung_box(series: pd.Series, lags=(10, 20, 40)) -> pd.DataFrame:
    """Kiểm định Ljung-Box: xét chung nhiều lag thay vì nhìn từng lag một.

        H0: r_1 = r_2 = ... = r_h = 0 (không có tự tương quan đến lag h)

        Q = n(n + 2) · Σ_{k=1..h} r_k² / (n - k)   ~   χ²(h) nếu H0 đúng

    Cách đọc p-value:
        p < 0.05  → bác bỏ H0, chuỗi có tự tương quan (không phải white noise)
        p ≥ 0.05  → chưa đủ căn cứ bác bỏ H0, chuỗi phù hợp với white noise
    """
    return acorr_ljungbox(series.dropna(), lags=list(lags))


def share_inside_band(series: pd.Series, nlags: int = 40) -> float:
    """Tỉ lệ lag từ 1 đến ``nlags`` có |ACF| nằm trong dải ±1.96/√n.

    White noise cho kết quả khoảng 0.95: trung bình cứ 20 lag có 1 lag vượt dải do ngẫu nhiên.
    """
    table = acf_pacf_table(series, nlags)
    return float((~table["acf_significant"]).mean())
