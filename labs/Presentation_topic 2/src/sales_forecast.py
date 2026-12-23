"""Daily store sales: load the DSR workbook and backtest statistical forecasts.

Data: ``data/tpc-data/DSR_- 08.2026.xlsx``, sheet ``Sales data`` (one store, daily,
2025-01-01..2026-08-31). The workbook is an internal report and stays local
(gitignored). Artifacts written to ``experiments/sales_daily/results/`` hold only
scale-free metrics and sales as an index (mean daily sales of 2025 = 100), never
the raw VND figures.

Protocol: rolling origin by calendar month. For each test month, fit on every day
up to the end of the previous month and forecast the whole month in one shot.

Machine learning: XGBoost on lag and calendar features, forecasting the month
recursively (each predicted day becomes a lag for the next one). Unlike the
statistical methods it also sees a holiday flag, which is known in advance.

Identification (``describe_series``): STL decomposition, ACF/PACF of the series and of
its seasonal difference, stationarity tests and the AIC of candidate SARIMA orders,
written to ``eda.json`` for the slides.

Run:  .venv/bin/python "labs/Presentation_topic 2/src/sales_forecast.py"
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Dict, List

import numpy as np
import openpyxl
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf
from statsmodels.tsa.statespace.sarimax import SARIMAX
from xgboost import XGBRegressor

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = PROJECT_ROOT / "data" / "tpc-data" / "DSR_- 08.2026.xlsx"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "experiments" / "sales_daily" / "results"

SEASON = 7
TEST_MONTHS = ["2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08"]
METHODS = ["Naive", "Seasonal Naive", "SES", "Holt-Winters", "ARIMA(1,1,1)", "SARIMA"]
ML_METHODS = ["XGBoost"]
ALL_METHODS = METHODS + ML_METHODS

# Days with known demand spikes in Vietnam (fixed-date occasions plus Tet 2025/2026).
HOLIDAYS = pd.to_datetime(
    [f"{y}-{md}" for y in (2025, 2026) for md in ("01-01", "02-14", "03-08", "04-30", "05-01", "09-02", "10-20", "12-24", "12-25")]
    + [str(d.date()) for d in pd.date_range("2025-01-28", "2025-02-02")]
    + [str(d.date()) for d in pd.date_range("2026-02-16", "2026-02-21")]
)
LAGS = [1, 2, 3, 4, 5, 6, 7, 14, 21, 28]
XGB_PARAMS = dict(n_estimators=400, learning_rate=0.03, max_depth=4, subsample=0.8,
                  colsample_bytree=0.8, min_child_weight=3, random_state=0, n_jobs=4)
CHANNELS = ["Dine in", "Delivery", "TA - Ecom", "TA - Customer", "Aggregator"]

# Column positions in the "Sales data" sheet (header on row 4, data from row 5).
_Y2025 = {"date": 5, "channels": range(6, 11), "sales": 11, "tc": 17}
_Y2026 = {"date": 24, "channels": range(25, 30), "sales": 30, "tc": 36, "bp": 38, "store_fc": 39}
# 2026 only: planning and labour columns of the same sheet.
_OPS2026 = {"fc_docket": 40, "completion": 41, "fc_wh": 42, "actual_wh": 43, "col": 44, "productivity": 45}
_COL_TARGET_CELL = (2, 43)  # row 2 (1-based) of the sheet holds the store's COL target


def load_sales(path: Path = DATA_PATH) -> pd.DataFrame:
    """Daily frame indexed by date: channel sales, sales, tc, bp, store_fc (VND) and, for 2026,
    the planning / labour columns fc_docket, completion, fc_wh, actual_wh, col, productivity."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Sales data"].iter_rows(min_row=5, values_only=True))
    records = []
    for row in rows:
        for cols in (_Y2025, _Y2026):
            date = row[cols["date"]] if len(row) > cols["date"] else None
            sales = row[cols["sales"]] if len(row) > cols["sales"] else None
            if date is None or not sales:
                continue
            rec = {"date": pd.Timestamp(date), "sales": float(sales), "tc": row[cols["tc"]]}
            rec.update({name: row[i] for name, i in zip(CHANNELS, cols["channels"])})
            rec["bp"] = row[cols["bp"]] if "bp" in cols else None
            rec["store_fc"] = row[cols["store_fc"]] if "store_fc" in cols else None
            for name, i in _OPS2026.items():
                rec[name] = row[i] if cols is _Y2026 and len(row) > i else None
            records.append(rec)
    df = pd.DataFrame(records).set_index("date").sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")
    return df.asfreq("D")


def to_index(values, base: float):
    """Express VND sales as an index where the 2025 mean daily sales equals 100."""
    return np.asarray(values, dtype=float) / base * 100


def calendar_features(dates: pd.DatetimeIndex, holidays: bool = True) -> pd.DataFrame:
    """Features known in advance for any date."""
    cal = pd.DataFrame({"dow": dates.dayofweek, "day": dates.day, "month": dates.month}, index=dates)
    if holidays:
        cal["holiday"] = dates.isin(HOLIDAYS).astype(int)
    return cal


def lag_features(history: np.ndarray) -> Dict[str, float]:
    """Lags and a 7-day mean computed from the values before the target day (log scale)."""
    feats = {f"lag_{k}": history[-k] for k in LAGS}
    feats["mean_7"] = float(np.mean(history[-7:]))
    feats["mean_28"] = float(np.mean(history[-28:]))
    return feats


def xgb_design(train: pd.Series, holidays: bool = True) -> pd.DataFrame:
    """Supervised table: one row per training day with lag + calendar features and target y."""
    y = np.log(train.to_numpy())
    cal = calendar_features(train.index, holidays)
    rows = [{**lag_features(y[:t]), **cal.iloc[t].to_dict(), "y": y[t]} for t in range(max(LAGS), len(y))]
    return pd.DataFrame(rows, index=train.index[max(LAGS):])


def xgb_forecast(train: pd.Series, horizon: int, holidays: bool = True, return_model: bool = False):
    """Fit XGBoost on log sales, then forecast recursively: each prediction feeds the next lags."""
    table = xgb_design(train, holidays)
    X, y = table.drop(columns="y"), table["y"]
    model = XGBRegressor(**XGB_PARAMS).fit(X, y)
    history = list(np.log(train.to_numpy()))
    future = pd.date_range(train.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D")
    cal = calendar_features(future, holidays)
    preds = []
    for t in range(horizon):
        row = pd.DataFrame([{**lag_features(np.asarray(history)), **cal.iloc[t].to_dict()}])[X.columns]
        p = float(model.predict(row)[0])
        preds.append(p)
        history.append(p)
    out = np.exp(np.array(preds))
    return (out, model, X.columns.tolist()) if return_model else out


def forecast_methods(train: pd.Series, horizon: int) -> Dict[str, np.ndarray]:
    """Forecast `horizon` days ahead with each statistical method and XGBoost."""
    out: Dict[str, np.ndarray] = {}
    out["Naive"] = np.repeat(train.iloc[-1], horizon)
    out["Seasonal Naive"] = np.resize(train.iloc[-SEASON:].to_numpy(), horizon)
    out["SES"] = SimpleExpSmoothing(train).fit().forecast(horizon).to_numpy()
    out["Holt-Winters"] = (
        ExponentialSmoothing(train, trend="add", damped_trend=True, seasonal="add", seasonal_periods=SEASON)
        .fit().forecast(horizon).to_numpy()
    )
    out["ARIMA(1,1,1)"] = SARIMAX(train, order=(1, 1, 1)).fit(disp=False).forecast(horizon).to_numpy()
    out["SARIMA"] = (
        SARIMAX(train, order=(1, 0, 1), seasonal_order=(0, 1, 1, SEASON)).fit(disp=False)
        .forecast(horizon).to_numpy()
    )
    out["XGBoost"] = xgb_forecast(train, horizon)
    return out


def score(actual: np.ndarray, forecast: np.ndarray, train: np.ndarray, base: float) -> Dict[str, float]:
    """MSE and MAE (index units, `base` = 100), MAPE (%), R2 against the test-month mean,
    MASE (scaled by in-sample weekly seasonal-naive MAE) and month-total bias (%)."""
    err = actual - forecast
    err_index = to_index(err, base)
    scale = np.mean(np.abs(train[SEASON:] - train[:-SEASON]))
    return {
        "MSE": float(np.mean(err_index ** 2)),
        "MAE": float(np.mean(np.abs(err_index))),
        "R2": float(1 - np.sum(err ** 2) / np.sum((actual - actual.mean()) ** 2)),
        "MAPE": float(100 * np.mean(np.abs(err) / actual)),
        "MASE": float(np.mean(np.abs(err)) / scale),
        "bias_total": float(100 * (forecast.sum() / actual.sum() - 1)),
    }


def backtest(df: pd.DataFrame, months: List[str] = TEST_MONTHS) -> pd.DataFrame:
    """One row per (month, method) with MSE, MAE, MAPE, R2, MASE and month-total bias."""
    base = df.loc["2025", "sales"].mean()
    rows = []
    for month in months:
        start = pd.Timestamp(month + "-01")
        train = df.loc[: start - pd.Timedelta(days=1), "sales"]
        test = df.loc[month, "sales"]
        fcs = forecast_methods(train, len(test))
        fcs["Store forecast"] = df.loc[month, "store_fc"].to_numpy(dtype=float)
        for name, fc in fcs.items():
            rows.append({"month": month, "method": name, **score(test.to_numpy(), fc, train.to_numpy(), base)})
    return pd.DataFrame(rows)


SARIMA_CANDIDATES = [(1, 0, 0), (0, 0, 1), (1, 0, 1), (2, 0, 0), (2, 0, 1)]
# A normal Sunday and a public holiday: worked examples of y = T + S + R.
STL_EXAMPLES = ["2025-09-14", "2025-09-02"]
ARIMA_CANDIDATES = [(0, 1, 1), (1, 1, 1), (2, 1, 1), (1, 1, 2), (0, 1, 2)]
ACF_LAGS = [1, 2, 3, 7, 14, 21, 28]


def describe_series(sales: pd.Series) -> dict:
    """Facts used to identify the model: STL strengths, ACF/PACF before and after the
    seasonal difference, stationarity tests, AIC of candidate SARIMA(p,0,q)(0,1,1)7."""
    warnings.filterwarnings("ignore")
    stl = STL(sales, period=SEASON, robust=True).fit()
    resid = stl.resid
    out = {
        "stl_strength_season": float(max(0, 1 - resid.var() / (resid + stl.seasonal).var())),
        "stl_strength_trend": float(max(0, 1 - resid.var() / (resid + stl.trend).var())),
        "stl_season_by_dow": [float(v) for v in stl.seasonal.groupby(sales.index.dayofweek).mean()],
        "stl_trend_by_year": {str(y): float(v) for y, v in stl.trend.groupby(sales.index.year).mean().items()},
        "stl_resid_top": {str(d.date()): float(v) for d, v in resid.abs().nlargest(5).items()},
        "stl_examples": {d: {"y": float(sales[d]), "T": float(stl.trend[d]), "S": float(stl.seasonal[d]), "R": float(resid[d])}
                         for d in STL_EXAMPLES if d in sales.index},
    }
    for name, x in (("raw", sales), ("diff1", sales.diff().dropna()), ("diff7", sales.diff(SEASON).dropna())):
        a = acf(x, nlags=28)
        p = pacf(x, nlags=28, method="ywm")
        out[f"acf_{name}"] = {k: float(a[k]) for k in ACF_LAGS}
        out[f"pacf_{name}"] = {k: float(p[k]) for k in ACF_LAGS}
        out[f"kpss_p_{name}"] = float(kpss(x, nlags="auto")[1])
        out[f"adf_p_{name}"] = float(adfuller(x)[1])
    out["acf_ci"] = float(1.96 / np.sqrt(len(sales)))
    out["sarima_aic"] = {
        str(order): float(SARIMAX(sales, order=order, seasonal_order=(0, 1, 1, SEASON)).fit(disp=False).aic)
        for order in SARIMA_CANDIDATES
    }
    return out


def col_target(path: Path = DATA_PATH) -> float:
    """The store's cost-of-labour target (share of sales) from the header of the Sales data sheet."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    row = next(wb["Sales data"].iter_rows(min_row=_COL_TARGET_CELL[0], max_row=_COL_TARGET_CELL[0], values_only=True))
    return float(row[_COL_TARGET_CELL[1]])


COMPLETION_BINS = [0, 0.8, 0.9, 1.1, 1.2, np.inf]
COMPLETION_LABELS = ["< 80%", "80–90%", "90–110%", "110–120%", "> 120%"]


def describe_business(df: pd.DataFrame, target: float) -> dict:
    """How good is the store's own Forecast Sales column, and what a miss does to labour cost.
    Only ratios are returned: no VND."""
    d = df.dropna(subset=["store_fc"]).copy()
    ape = (d["store_fc"] - d["sales"]).abs() / d["sales"] * 100
    month_total = d.groupby(d.index.to_period("M"))[["store_fc", "sales"]].sum()
    d["bucket"] = pd.cut(d["sales"] / d["store_fc"], COMPLETION_BINS, labels=COMPLETION_LABELS)
    by_bucket = d.groupby("bucket", observed=False).agg(days=("col", "size"), col=("col", "mean"))
    # Share of days whose plan equals the most common plan value of the same weekday in that month:
    # a high share means one fixed weekly template per month, edited by hand on a few days.
    mode = d.groupby([d.index.to_period("M"), d.index.dayofweek])["store_fc"].transform(lambda x: x.round(0).mode().iloc[0])
    template_share = float(100 * np.isclose(d["store_fc"].round(0), mode).mean())
    return {
        "plan_days": int(len(d)),
        "plan_start": str(d.index.min().date()),
        "plan_end": str(d.index.max().date()),
        "fc_equals_bp_days": int(np.isclose(d["store_fc"], d["bp"]).sum()),
        "fc_mape": float(ape.mean()),
        "fc_mape_by_month": {str(k): float(v) for k, v in ape.groupby(d.index.to_period("M")).mean().items()},
        "fc_month_total_bias": {str(k): float(100 * (r.store_fc / r.sales - 1)) for k, r in month_total.iterrows()},
        "fc_share_miss_20": float(100 * (ape > 20).mean()),
        "fc_template_share": template_share,
        "fc_share_miss_30": float(100 * (ape > 30).mean()),
        "corr_fc_wh": float(d["store_fc"].corr(d["fc_wh"])),
        "col_target": float(100 * target),
        "col_mean": float(100 * d["col"].mean()),
        "col_share_above_target": float(100 * (d["col"] > target).mean()),
        "col_by_completion": {str(k): {"days": int(r.days), "col": float(100 * r.col)} for k, r in by_bucket.iterrows()},
    }


def describe_arima(sales: pd.Series, base: float) -> dict:
    """AIC (full series, index units) and mean backtest MAPE (fitted on VND, like backtest())
    of non-seasonal ARIMA(p,1,q) candidates."""
    index = sales / base * 100
    out = {}
    for order in ARIMA_CANDIDATES:
        mape = []
        for month in TEST_MONTHS:
            train = sales.loc[: pd.Timestamp(month + "-01") - pd.Timedelta(days=1)]
            test = sales.loc[month].to_numpy()
            fc = SARIMAX(train, order=order).fit(disp=False).forecast(len(test)).to_numpy()
            mape.append(100 * np.mean(np.abs(test - fc) / test))
        out[str(order)] = {"aic": float(SARIMAX(index, order=order).fit(disp=False).aic), "mape": float(np.mean(mape))}
    return out


def write_eda(df: pd.DataFrame) -> dict:
    base = df.loc["2025", "sales"].mean()
    eda = describe_series(df["sales"] / base * 100)
    eda["arima_candidates"] = describe_arima(df["sales"], base)
    eda["biz"] = describe_business(df, col_target())
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "eda.json").write_text(json.dumps(eda, ensure_ascii=False, indent=1))
    return eda


def run() -> dict:
    warnings.filterwarnings("ignore")
    df = load_sales()
    base = df.loc["2025", "sales"].mean()
    bt = backtest(df)
    summary = bt.groupby("method")[["MSE", "MAE", "MAPE", "R2", "MASE"]].mean().reindex(ALL_METHODS + ["Store forecast"])
    wins = bt[bt.method.isin(METHODS)].loc[lambda d: d.groupby("month").MAPE.idxmin()]
    wins_all = bt[bt.method.isin(ALL_METHODS)].loc[lambda d: d.groupby("month").MAPE.idxmin()]

    folds = {}
    for month in TEST_MONTHS:
        start = pd.Timestamp(month + "-01")
        train = df.loc[: start - pd.Timedelta(days=1), "sales"]
        test = df.loc[month, "sales"]
        fcs = forecast_methods(train, len(test))
        folds[month] = {
            "train_tail_dates": [d.strftime("%Y-%m-%d") for d in train.index[-28:]],
            "train_tail": [round(v, 1) for v in to_index(train.iloc[-28:], base)],
            "test_dates": [d.strftime("%Y-%m-%d") for d in test.index],
            "actual": [round(v, 1) for v in to_index(test, base)],
            "forecasts": {k: [round(v, 1) for v in to_index(f, base)] for k, f in fcs.items()},
        }

    # XGBoost ablation: same protocol, no holiday flag. Feature importance on the last fold.
    abl = []
    for month in TEST_MONTHS:
        start = pd.Timestamp(month + "-01")
        train = df.loc[: start - pd.Timedelta(days=1), "sales"]
        test = df.loc[month, "sales"].to_numpy()
        fc = xgb_forecast(train, len(test), holidays=False)
        abl.append({"month": month, **score(test, fc, train.to_numpy(), base)})
    abl = pd.DataFrame(abl)
    _, model, cols = xgb_forecast(train, len(test), return_model=True)
    gain = pd.Series(model.get_booster().get_score(importance_type="gain")).reindex(cols).fillna(0)
    gain = (100 * gain / gain.sum()).sort_values(ascending=False)

    idx = to_index(df["sales"], base)
    dow = pd.Series(idx, index=df.index).groupby(df.index.dayofweek).mean()
    weekly = pd.Series(idx, index=df.index).resample("W-SUN").mean()
    same = df["store_fc"].dropna()
    payload = {
        "note": "Sales are an index: mean daily sales in 2025 = 100. Raw VND figures are not stored.",
        "n_days": int(len(df)),
        "start": str(df.index.min().date()),
        "end": str(df.index.max().date()),
        "dates": [d.strftime("%Y-%m-%d") for d in df.index],
        "sales_index": [round(v, 1) for v in idx],
        "weekly_index": {"dates": [d.strftime("%Y-%m-%d") for d in weekly.index], "values": [round(v, 1) for v in weekly]},
        "dow_index": [round(v, 1) for v in dow],
        "growth_2026_vs_2025_pct": round(float(100 * (df.loc["2026-01":"2026-08", "sales"].sum() / df.loc["2025-01":"2025-08", "sales"].sum() - 1)), 1),
        "top_days": [{"date": d.strftime("%Y-%m-%d"), "index": round(float(v / base * 100), 1)}
                     for d, v in df["sales"].nlargest(6).items()],
        "store_fc_equals_bp_days": int((same == df.loc[same.index, "bp"]).sum()),
        "store_fc_days": int(len(same)),
        "backtest": bt.round(2).to_dict(orient="records"),
        "summary": {m: {k: round(float(v), 2) for k, v in r.items()} for m, r in summary.iterrows()},
        "monthly_winner": {r.month: r.method for r in wins.itertuples()},
        "monthly_winner_all": {r.month: r.method for r in wins_all.itertuples()},
        "folds": folds,
        "xgb_no_holiday": {
            "by_month": {r.month: round(float(r.MAPE), 2) for r in abl.itertuples()},
            "MAPE": round(float(abl.MAPE.mean()), 2),
            "MASE": round(float(abl.MASE.mean()), 2),
        },
        "xgb_importance_last_fold": {k: round(float(v), 1) for k, v in gain.items()},
        "last_fold": {"month": TEST_MONTHS[-1], **folds[TEST_MONTHS[-1]]},
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    write_eda(df)
    (RESULTS_DIR / "backtest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    bt.round(2).to_csv(RESULTS_DIR / "backtest_by_month.csv", index=False)
    summary.round(2).to_csv(RESULTS_DIR / "backtest_summary.csv")
    return payload


if __name__ == "__main__":
    result = run()
    print(pd.DataFrame(result["summary"]).T.to_string())
    print("Winner per month (statistical):", result["monthly_winner"])
    print("Winner per month (incl. XGBoost):", result["monthly_winner_all"])
