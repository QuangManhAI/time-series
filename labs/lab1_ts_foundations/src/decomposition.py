"""Bài 3: phân rã chuỗi thành trend (T), seasonal (S) và residual (R).

    Dạng cộng: y_t = T_t + S_t + R_t   (biên độ mùa vụ không đổi)
    Dạng nhân: y_t = T_t × S_t × R_t   (biên độ mùa vụ tăng theo mức của chuỗi)
"""
from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL, seasonal_decompose


def decompose(series: pd.Series, method: str = "stl", model: str = "multiplicative",
              period: int = 12) -> pd.DataFrame:
    """Phân rã chuỗi, trả về các cột observed, trend, seasonal, resid.

    ``classical``: trend là trung bình trượt căn giữa. Với chu kỳ 12:

        T_t = (½·y_{t-6} + y_{t-5} + ... + y_{t+5} + ½·y_{t+6}) / 12

    Hệ số mùa vụ của mỗi tháng là trung bình của y_t / T_t (dạng cộng: y_t - T_t) qua các năm,
    nên giống nhau ở mọi năm. Trend và resid bị NaN ở 6 tháng đầu và 6 tháng cuối.

    ``stl``: ước lượng T và S bằng LOESS (hồi quy cục bộ), nên mùa vụ được phép thay đổi dần.
    ``robust=True`` giảm trọng số của các điểm bất thường.

    STL chỉ có dạng cộng. Muốn dạng nhân thì phân rã log(y) rồi lấy exp:

        log y = log T + log S + log R   →   y = T × S × R

    Khi đó seasonal và resid là hệ số quanh 1 (ví dụ 1.18 = cao hơn trend 18%).
    """
    if method == "classical":
        r = seasonal_decompose(series, model=model, period=period)
        return pd.DataFrame({"observed": r.observed, "trend": r.trend,
                             "seasonal": r.seasonal, "resid": r.resid})
    if method != "stl":
        raise ValueError(f"unknown method {method!r}")
    # Dạng nhân: chuyển phép nhân thành phép cộng bằng log, cuối cùng đổi lại bằng exp.
    target = np.log(series) if model == "multiplicative" else series
    r = STL(target, period=period, robust=True).fit()
    parts = pd.DataFrame({"observed": target, "trend": r.trend, "seasonal": r.seasonal, "resid": r.resid})
    return np.exp(parts) if model == "multiplicative" else parts


def seasonal_strength(parts: pd.DataFrame, multiplicative: bool = True) -> Dict[str, float]:
    """Độ mạnh của trend và mùa vụ (Hyndman), nằm trong [0, 1]; càng gần 1 càng mạnh.

        F_T = max(0, 1 - Var(R) / Var(T + R))
        F_S = max(0, 1 - Var(R) / Var(S + R))

    Ý nghĩa: nếu residual nhỏ so với thành phần đang xét thì tỉ số gần 0 và F gần 1.
    Công thức dành cho dạng cộng, nên với dạng nhân phải lấy log các thành phần trước.
    """
    p = np.log(parts) if multiplicative else parts
    p = p.dropna()  # classical có NaN ở hai đầu
    resid_var = p["resid"].var()
    return {
        "trend_strength": float(max(0.0, 1 - resid_var / (p["trend"] + p["resid"]).var())),
        "seasonal_strength": float(max(0.0, 1 - resid_var / (p["seasonal"] + p["resid"]).var())),
    }
