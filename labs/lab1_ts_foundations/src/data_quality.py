"""Bài 4: giả lập và xử lý giá trị thiếu, outlier.

AirPassengers gốc không có giá trị thiếu, nên lỗi được tạo ra có chủ đích. Nhờ biết giá trị
thật, ta đo được phương pháp nào xử lý tốt hơn.
"""
from __future__ import annotations

from typing import Tuple

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL


def inject_missing(series: pd.Series, n_points: int = 8, gap: Tuple[int, int] = (60, 64),
                   seed: int = 7) -> pd.Series:
    """Bản sao của chuỗi với ``n_points`` điểm NaN rời rạc và một khoảng trống liên tiếp.

    ``gap = (a, b)`` xoá các vị trí a, a+1, ..., b-1. Điểm rời rạc không bao giờ rơi vào hai đầu
    chuỗi hoặc sát khoảng trống, nên luôn có giá trị ở hai bên để nội suy.
    """
    out = series.copy()
    rng = np.random.default_rng(seed)
    # Các vị trí được phép xoá: bỏ hai đầu chuỗi, khoảng trống và hai điểm kề nó.
    candidates = np.setdiff1d(np.arange(1, len(out) - 1), np.arange(gap[0] - 1, gap[1] + 1))
    out.iloc[rng.choice(candidates, size=n_points, replace=False)] = np.nan
    out.iloc[gap[0]:gap[1]] = np.nan
    return out


def inject_outliers(series: pd.Series, positions=(30, 85, 120), factors=(1.6, 0.5, 1.5)) -> pd.Series:
    """Bản sao của chuỗi, mỗi vị trí được nhân với một hệ số: y'_t = f · y_t.

    f > 1 tạo đỉnh bất thường, f < 1 tạo đáy bất thường.
    """
    out = series.copy()
    for pos, f in zip(positions, factors):  # noqa: B905
        out.iloc[pos] = out.iloc[pos] * f
    return out


def fill_missing(series: pd.Series, method: str) -> pd.Series:
    """Điền giá trị thiếu.

    ``ffill`` (forward-fill): lặp lại giá trị gần nhất trước đó, ŷ_t = y_a.
        Chỉ dùng quá khứ, nhưng tạo bậc phẳng khi chuỗi đang tăng hoặc giảm.

    ``interpolate``: nối thẳng hai điểm đã biết ở hai đầu khoảng trống, tại thời điểm a < t < b:

        ŷ_t = y_a + (y_b - y_a) · (t - a) / (b - a)

        Bám xu hướng tốt hơn, nhưng dùng cả giá trị tương lai y_b. ``method="time"`` tính
        khoảng cách theo số ngày thật, vì các tháng dài ngắn khác nhau.
    """
    if method == "ffill":
        return series.ffill()
    if method == "interpolate":
        return series.interpolate(method="time")
    raise ValueError(f"unknown method {method!r}")


def outliers_rolling(series: pd.Series, window: int = 12, k: float = 2.5) -> pd.Series:
    """Outlier theo trung bình và độ lệch chuẩn trượt:

        |y_t - m_t| > k · s_t

    m_t, s_t là trung bình và độ lệch chuẩn của ``window`` điểm quanh t (cửa sổ căn giữa), nên
    ngưỡng đi theo trend. Nhược điểm: cửa sổ 12 tháng chứa cả đỉnh và đáy mùa vụ, và chứa
    chính điểm bất thường, làm s_t lớn và dễ bỏ sót.
    """
    mean = series.rolling(window, center=True, min_periods=window // 2).mean()
    std = series.rolling(window, center=True, min_periods=window // 2).std()
    return (series - mean).abs() > k * std


def outliers_zscore(series: pd.Series, threshold: float = 3.0) -> pd.Series:
    """Outlier theo z-score toàn cục:

        z_t = (y_t - ȳ) / s,   gắn cờ khi |z_t| > threshold

    Với phân phối chuẩn, |z| > 3 chỉ xảy ra khoảng 0.27% số lần. Không phù hợp khi áp thẳng lên
    chuỗi có trend, vì trend làm s rất lớn.
    """
    return ((series - series.mean()) / series.std()).abs() > threshold


def outliers_iqr(series: pd.Series, k: float = 1.5) -> pd.Series:
    """Outlier theo khoảng tứ phân vị (quy tắc của boxplot):

        IQR = Q3 - Q1,   gắn cờ khi y_t < Q1 - k·IQR hoặc y_t > Q3 + k·IQR

    Q1, Q3 là phân vị 25% và 75%, k thường bằng 1.5. Ít bị chính outlier ảnh hưởng hơn z-score,
    nhưng cũng không phù hợp khi áp thẳng lên chuỗi có trend.
    """
    q1, q3 = series.quantile([0.25, 0.75])
    return (series < q1 - k * (q3 - q1)) | (series > q3 + k * (q3 - q1))


def outliers_on_residual(series: pd.Series, method: str = "zscore", period: int = 12) -> pd.Series:
    """Loại trend và mùa vụ trước, rồi mới tìm outlier trên phần dư:

        R_t = log y_t - T_t - S_t   (T, S từ STL trên log y)

    sau đó áp z-score hoặc IQR lên R_t. Dùng log vì biên độ mùa vụ tăng theo mức của chuỗi.
    ``robust=True`` giúp outlier không kéo lệch T và S, nên nó hiện rõ trong R_t.
    """
    resid = STL(np.log(series), period=period, robust=True).fit().resid
    return outliers_zscore(resid) if method == "zscore" else outliers_iqr(resid)
