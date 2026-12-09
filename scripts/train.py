"""Train, backtest and forecast. Writes artifacts/forecast.joblib and eval/outputs/metrics.json.

Run: python -m scripts.train
Time-based split: the last 12 weeks are the test window; nothing after the cutoff is used for training or product stats.
"""

import json
import time
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from app.ml.features import FEATURES, MIN_HISTORY, features_at, product_stats

SEED = 42
TEST_WEEKS = 12
VAL_WEEKS = 12
HORIZON = 10  # weeks forecast beyond the data
OUT = Path("eval/outputs")
Path("artifacts").mkdir(exist_ok=True)

BASE = dict(
    n_estimators=400,
    learning_rate=0.04,
    num_leaves=31,
    min_child_samples=30,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    random_state=SEED,
    n_jobs=2,
    verbose=-1,
)
VARIANTS = {  # (objective params, log1p target?)
    "L2 on units": ({"objective": "regression"}, False),
    "L1 on units": ({"objective": "regression_l1"}, False),
    "L2 on log1p(units)": ({"objective": "regression"}, True),
}


def load() -> tuple[pd.DataFrame, np.ndarray, list[pd.Timestamp], np.ndarray]:
    df = pd.read_csv("data/processed/weekly.csv.gz", parse_dates=["week_start"])
    weeks = sorted(df["week_start"].unique())
    wk_idx = {w: i for i, w in enumerate(weeks)}
    prods = sorted(df["stock_code"].unique())
    p_idx = {p: i for i, p in enumerate(prods)}
    U = np.zeros((len(prods), len(weeks)))
    rev = np.zeros_like(U)
    first = np.full(len(prods), len(weeks))
    for r in df.itertuples():
        i, j = p_idx[r.stock_code], wk_idx[r.week_start]
        U[i, j] = r.units
        rev[i, j] = r.revenue
        first[i] = min(first[i], j)
    meta = df.groupby("stock_code").agg(description=("description", "first")).loc[prods].reset_index()
    return meta, U, [pd.Timestamp(w) for w in weeks], first, rev


def build_training(U, weeks, first, upto: int, stats: dict):
    X, y = [], []
    for t in range(MIN_HISTORY, upto):
        f = features_at(U, t, weeks[t], stats, first)
        keep = first <= t - 4  # product has been alive at least 4 weeks
        X.append(f[keep])
        y.append(U[keep, t])
    return pd.concat(X, ignore_index=True), np.concatenate(y)


def fit(X, y, params, log_target: bool, **extra):
    m = lgb.LGBMRegressor(**{**BASE, **params, **extra})
    m.fit(X, np.log1p(y) if log_target else y)
    return m


def predict(m, X, log_target: bool):
    p = m.predict(X)
    return np.maximum(np.expm1(p) if log_target else p, 0.0)


def recursive(models: dict, U, weeks, first, stats, start: int, steps: int, future_weeks=None):
    """Forecast weeks start..start+steps-1 feeding the median forecast back in as history. models: p50 (and p10, p90)."""
    n = U.shape[0]
    cols = start + steps
    W = np.zeros((n, cols))
    W[:, :start] = U[:, :start]
    lo, hi = np.zeros((n, steps)), np.zeros((n, steps))
    for h in range(steps):
        t = start + h
        wk = weeks[t] if t < len(weeks) else future_weeks[t - len(weeks)]
        f = features_at(W, t, wk, stats, first)
        mid = predict(models["p50"][0], f, models["p50"][1])
        W[:, t] = mid
        lo[:, h] = np.minimum(predict(models["p10"][0], f, models["p10"][1]), mid)
        hi[:, h] = np.maximum(predict(models["p90"][0], f, models["p90"][1]), mid)
    return W[:, start:], lo, hi


def metrics(actual, pred, groups: dict) -> dict:
    def one(mask):
        a, p = actual[mask], pred[mask]
        return {
            "mae": round(float(np.abs(a - p).mean()), 3),
            "wape_pct": round(100 * float(np.abs(a - p).sum() / max(a.sum(), 1e-9)), 1),
            "n_product_weeks": int(mask.sum()),
        }

    out = {"overall": one(np.ones(actual.shape[0], bool))}
    for g, mask in groups.items():
        out[g] = one(mask)
    return out


def abc_classes(rev: np.ndarray, upto: int) -> np.ndarray:
    r = rev[:, :upto].sum(axis=1)
    order = np.argsort(-r)
    share = np.cumsum(r[order]) / r.sum()
    cls = np.empty(len(r), dtype="<U1")
    cls[order] = np.where(share <= 0.8, "A", np.where(share <= 0.95, "B", "C"))
    # the product that crosses 80% belongs to A
    cls[order[np.searchsorted(share, 0.8)]] = "A"
    return cls


def main() -> None:
    t0 = time.time()
    meta, U, weeks, first, rev = load()
    n, T = U.shape
    cut = T - TEST_WEEKS
    report: dict = {
        "seed": SEED,
        "products": n,
        "weeks": T,
        "cutoff_week": str(weeks[cut].date()),
        "test_weeks": TEST_WEEKS,
        "train_weeks": cut,
        "date_range": [str(weeks[0].date()), str(weeks[-1].date())],
    }
    abc = abc_classes(rev, cut)
    report["abc_counts"] = {k: int((abc == k).sum()) for k in "ABC"}
    groups = {f"class_{k}": abc == k for k in "ABC"}
    actual = U[:, cut:]

    # 1. choose the objective on a validation window that ends at the cutoff (no test data involved)
    vcut = cut - VAL_WEEKS
    vstats = product_stats(U, vcut)
    Xv, yv = build_training(U, weeks, first, vcut, vstats)
    val = {}
    for name, (params, lg) in VARIANTS.items():
        m = fit(Xv, yv, params, lg)
        mods = {"p50": (m, lg), "p10": (m, lg), "p90": (m, lg)}
        pred, _, _ = recursive(mods, U, weeks, first, vstats, vcut, VAL_WEEKS)
        val[name] = round(float(np.abs(U[:, vcut:cut] - pred).mean()), 3)
    best = min(val, key=val.get)
    report["validation_mae_by_objective"] = val
    report["chosen_objective"] = best
    params, lg = VARIANTS[best]
    print("validation MAE", val, "->", best)
    if "--val-only" in __import__("sys").argv:
        return

    # 2. fit on all weeks before the cutoff, forecast the test window recursively and one step at a time
    stats = product_stats(U, cut)
    X, y = build_training(U, weeks, first, cut, stats)
    m50 = fit(X, y, params, lg)
    m10 = fit(X, y, {"objective": "quantile", "alpha": 0.1}, False)
    m90 = fit(X, y, {"objective": "quantile", "alpha": 0.9}, False)
    models = {"p50": (m50, lg), "p10": (m10, False), "p90": (m90, False)}
    pred, lo, hi = recursive(models, U, weeks, first, stats, cut, TEST_WEEKS)
    base_flat = np.repeat(U[:, cut - 4 : cut].mean(axis=1, keepdims=True), TEST_WEEKS, axis=1)

    live = first <= cut - 4

    def sub(a):
        return a[live]

    g_live = {k: v[live] for k, v in groups.items()}
    report["horizon_12w"] = {  # the planning use case: forecast 12 weeks ahead from the cutoff
        "model": metrics(
            sub(actual).ravel(), sub(pred).ravel(), {k: np.repeat(v, TEST_WEEKS) for k, v in g_live.items()}
        ),
        "baseline_ma4": metrics(
            sub(actual).ravel(), sub(base_flat).ravel(), {k: np.repeat(v, TEST_WEEKS) for k, v in g_live.items()}
        ),
        "coverage_p10_p90_pct": round(100 * float(((sub(actual) >= sub(lo)) & (sub(actual) <= sub(hi))).mean()), 1),
        "mean_interval_width": round(float((sub(hi) - sub(lo)).mean()), 2),
    }
    # one-step-ahead: each test week predicted from actual history up to the previous week
    one, base1 = [], []
    for h in range(TEST_WEEKS):
        t = cut + h
        f = features_at(U, t, weeks[t], stats, first)
        one.append(predict(m50, f, lg))
        base1.append(U[:, t - 4 : t].mean(axis=1))
    one, base1 = np.column_stack(one), np.column_stack(base1)
    report["one_step"] = {
        "model": metrics(
            sub(actual).ravel(), sub(one).ravel(), {k: np.repeat(v, TEST_WEEKS) for k, v in g_live.items()}
        ),
        "baseline_ma4": metrics(
            sub(actual).ravel(), sub(base1).ravel(), {k: np.repeat(v, TEST_WEEKS) for k, v in g_live.items()}
        ),
    }
    # mean absolute error by horizon week, model vs baseline
    report["mae_by_horizon_week"] = {
        "model": [round(float(np.abs(sub(actual)[:, h] - sub(pred)[:, h]).mean()), 2) for h in range(TEST_WEEKS)],
        "baseline_ma4": [
            round(float(np.abs(sub(actual)[:, h] - sub(base_flat)[:, h]).mean()), 2) for h in range(TEST_WEEKS)
        ],
    }
    report["mean_weekly_units_test"] = round(float(sub(actual).mean()), 2)
    imp = pd.Series(m50.feature_importances_, index=FEATURES).sort_values(ascending=False)
    report["feature_importance_top"] = {k: int(v) for k, v in imp.head(8).items()}
    mm = report["horizon_12w"]
    print(
        "12w model",
        mm["model"]["overall"],
        "baseline",
        mm["baseline_ma4"]["overall"],
        "coverage",
        mm["coverage_p10_p90_pct"],
    )
    print(
        "1-step model",
        report["one_step"]["model"]["overall"],
        "baseline",
        report["one_step"]["baseline_ma4"]["overall"],
    )

    backtest = {
        "weeks": [str(w.date()) for w in weeks[cut:]],
        "actual": actual,
        "p50": pred,
        "p10": lo,
        "p90": hi,
        "baseline": base_flat,
    }

    # 3. production model: refit on every week, forecast beyond the data
    stats_all = product_stats(U, T)
    Xa, ya = build_training(U, weeks, first, T, stats_all)
    mods_all = {
        "p50": (fit(Xa, ya, params, lg), lg),
        "p10": (fit(Xa, ya, {"objective": "quantile", "alpha": 0.1}, False), False),
        "p90": (fit(Xa, ya, {"objective": "quantile", "alpha": 0.9}, False), False),
    }
    future_weeks = [weeks[-1] + pd.Timedelta(weeks=i + 1) for i in range(HORIZON)]
    fp, flo, fhi = recursive(mods_all, U, weeks, first, stats_all, T, HORIZON, future_weeks)
    future = {"weeks": [str(w.date()) for w in future_weeks], "p50": fp, "p10": flo, "p90": fhi}
    report["forecast_weeks"] = [future["weeks"][0], future["weeks"][-1]]
    report["trained_at"] = time.strftime("%Y-%m-%d %H:%M")
    report["train_seconds"] = round(time.time() - t0, 1)

    joblib.dump(
        {
            "meta": meta,
            "codes": meta["stock_code"].tolist(),
            "weeks": [str(w.date()) for w in weeks],
            "units": U,
            "revenue": rev,
            "first_week": first,
            "abc": abc,
            "abc_full": abc_classes(rev, T),
            "backtest": backtest,
            "future": future,
        },
        "artifacts/forecast.joblib",
        compress=3,
    )
    (OUT / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("done in", report["train_seconds"], "s")


if __name__ == "__main__":
    main()
