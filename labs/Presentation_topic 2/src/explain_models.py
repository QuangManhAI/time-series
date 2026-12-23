"""Worked numbers for the formula slides: how each model forecasts Saturday 01/08/2026.

Every model is fitted on all days up to 31/07/2026 (the last backtest fold) and the one-step
forecast is split into the terms of its formula. For the linear models the weight of each of the
last 28 days is d(forecast)/d(y_day) with the fitted parameters held fixed.

Output: experiments/sales_daily/results/explain.json (index, 2025 mean = 100; no VND).
Run:    .venv/bin/python "labs/Presentation_topic 2/src/explain_models.py"
"""

from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf

import sales_forecast as sf

TARGET = pd.Timestamp("2026-08-01")
N_DAYS = 28


def sarimax_weights(res, y: pd.Series) -> list:
    """Unit response of the one-step forecast to each of the last N_DAYS observations."""
    def one_step(values):
        return float(res.model.clone(values).filter(res.params).forecast(1).iloc[0])

    base, step = one_step(y), float(y.mean())
    out = []
    for k in range(N_DAYS, 0, -1):
        bumped = y.copy()
        bumped.iloc[-k] += step
        out.append((one_step(bumped) - base) / step)
    return out


def hw_one_step(y: np.ndarray, p: dict) -> tuple:
    """Additive damped Holt-Winters recursion; returns level, damped trend, season for step 1."""
    a, b, g, phi = (p[k] for k in ("smoothing_level", "smoothing_trend", "smoothing_seasonal", "damping_trend"))
    level, trend, season = p["initial_level"], p["initial_trend"], list(p["initial_seasons"])
    for t, obs in enumerate(y):
        s = season[t]
        prev = level + phi * trend
        new_level = a * (obs - s) + (1 - a) * prev
        trend = b * (new_level - level) + (1 - b) * phi * trend
        season.append(g * (obs - prev) + (1 - g) * s)
        level = new_level
    return level, phi * trend, season[len(y)]


def explain() -> dict:
    sales = sf.load_sales()["sales"]
    base = sales[sales.index.year == 2025].mean()
    y = sales[: TARGET - pd.Timedelta(days=1)]
    idx = y / base * 100
    ix = lambda v: float(v / base * 100)
    fc = {k: ix(v[0]) for k, v in sf.forecast_methods(y, 1).items()}
    out = {
        "actual": ix(sales[TARGET]),
        "forecast": fc,
        "days": [str(d.date()) for d in y.index[-N_DAYS:]],
        "y": idx.iloc[-N_DAYS:].tolist(),
        "y1": float(idx.iloc[-1]), "y2": float(idx.iloc[-2]), "y7": float(idx.iloc[-7]), "y8": float(idx.iloc[-8]),
    }
    zeros = [0.0] * N_DAYS
    w_naive, w_snaive = zeros.copy(), zeros.copy()
    w_naive[-1] = w_snaive[-7] = 1.0

    ses = sf.SimpleExpSmoothing(y).fit()
    a = float(ses.params["smoothing_level"])
    out["ses"] = {"alpha": a, "one_minus": 1 - a, "prev": ix(ses.level.iloc[-2]),
                  "new_part": a * out["y1"], "old_part": (1 - a) * ix(ses.level.iloc[-2])}
    w_ses = [a * (1 - a) ** (k - 1) for k in range(N_DAYS, 0, -1)]

    hw = sf.ExponentialSmoothing(y, trend="add", damped_trend=True, seasonal="add", seasonal_periods=sf.SEASON).fit()
    level, trend, season = hw_one_step(y.to_numpy(), hw.params)
    out["hw"] = {"alpha": float(hw.params["smoothing_level"]), "beta": float(hw.params["smoothing_trend"]),
                 "gamma": float(hw.params["smoothing_seasonal"]), "phi": float(hw.params["damping_trend"]),
                 "level": ix(level), "trend": ix(trend), "season": ix(season)}
    step = float(y.mean())
    w_hw = []
    for k in range(N_DAYS, 0, -1):
        bumped = y.to_numpy().copy()
        bumped[-k] += step
        w_hw.append((sum(hw_one_step(bumped, hw.params)) - level - trend - season) / step)

    ar = sf.SARIMAX(y, order=(1, 1, 1)).fit(disp=False)
    phi, theta = float(ar.params["ar.L1"]), float(ar.params["ma.L1"])
    d1, eps = ix(y.iloc[-1] - y.iloc[-2]), ix(ar.resid.iloc[-1])
    out["arima"] = {"phi": phi, "theta": theta, "diff": d1, "eps": eps, "ar_part": phi * d1, "ma_part": theta * eps}

    # Lag-7 autocorrelation: the ordinary difference keeps the weekly pattern, and so do the residuals.
    out["arima"]["acf7_diff1"] = float(acf(y.diff().dropna(), nlags=7)[7])
    out["arima"]["acf7_resid"] = float(acf(ar.resid.iloc[2:], nlags=7)[7])

    sa = sf.SARIMAX(y, order=(1, 0, 1), seasonal_order=(0, 1, 1, sf.SEASON)).fit(disp=False)
    phi, theta, big = (float(sa.params[k]) for k in ("ar.L1", "ma.L1", "ma.S.L7"))
    w1, e1, e7, e8 = ix(y.iloc[-1] - y.iloc[-8]), *(ix(sa.resid.iloc[-k]) for k in (1, 7, 8))
    out["sarima"] = {"phi": phi, "theta": theta, "Theta": big, "w": w1, "e1": e1, "e7": e7, "e8": e8,
                     "ar_part": phi * w1, "ma_part": theta * e1, "sma_part": big * e7 + theta * big * e8,
                     "short_part": phi * w1 + theta * e1}

    # Ljung-Box on the residuals: H0 = no autocorrelation up to lag 14 (two weeks).
    for name, res, burn, n_par in (("arima", ar, 2, 2), ("sarima", sa, 8, 3)):
        lb = acorr_ljungbox(res.resid.iloc[burn:], lags=[2 * sf.SEASON], model_df=n_par)
        out[name]["lb_p"] = float(lb["lb_pvalue"].iloc[0])

    out["weights"] = {"naive": w_naive, "snaive": w_snaive, "ses": w_ses, "hw": w_hw,
                      "arima": sarimax_weights(ar, y), "sarima": sarimax_weights(sa, y)}

    # XGBoost: start value, and the path of the target day through the first tree.
    _, model, cols = sf.xgb_forecast(y, 1, return_model=True)
    cal = sf.calendar_features(pd.DatetimeIndex([TARGET])).iloc[0].to_dict()
    row = {**sf.lag_features(np.log(y.to_numpy())), **cal}
    booster = model.get_booster()
    tree = booster.trees_to_dataframe().query("Tree == 0").set_index("ID")
    node, path = tree.loc["0-0"], []
    while node["Feature"] != "Leaf":
        yes = row[node["Feature"]] < node["Split"]
        in_log = node["Feature"].startswith(("lag", "mean"))
        conv = (lambda v: ix(np.exp(v))) if in_log else float
        path.append({"feature": node["Feature"], "value": conv(row[node["Feature"]]), "split": conv(node["Split"]), "less": bool(yes)})
        node = tree.loc[node["Yes"] if yes else node["No"]]
    leaf = float(node["Gain"])
    raw_score = json.loads(booster.save_config())["learner"]["learner_model_param"]["base_score"]
    start = float(raw_score.strip("[]"))
    total = np.log(fc["XGBoost"] * base / 100)
    out["xgb"] = {"start": ix(np.exp(start)), "tree1": float(np.exp(leaf)), "tree1_pct": 100 * float(np.expm1(leaf)),
                  "rest": float(np.exp(total - start - leaf)), "path": path}

    # The terms on the slides must add up to the backtest's own forecasts.
    checks = {
        "SES": out["ses"]["new_part"] + out["ses"]["old_part"],
        "Holt-Winters": sum(out["hw"][k] for k in ("level", "trend", "season")),
        "ARIMA(1,1,1)": out["y1"] + out["arima"]["ar_part"] + out["arima"]["ma_part"],
        "SARIMA": out["y7"] + out["sarima"]["short_part"] + out["sarima"]["sma_part"],
        "XGBoost": out["xgb"]["start"] * out["xgb"]["tree1"] * out["xgb"]["rest"],
    }
    for name, total in checks.items():
        assert abs(total - fc[name]) < 0.05, (name, total, fc[name])
    return out


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    result = explain()
    path = sf.RESULTS_DIR / "explain.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k not in ("days", "y", "weights")}, indent=1))
    for k, w in result["weights"].items():
        print(k, np.round(np.array(w) * 100, 1), "sum", round(sum(w), 3))
