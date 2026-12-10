"""Read models: products joined with their forecasts, cached in memory (400 products), refreshed on stock edits."""

import json
import threading
from pathlib import Path

import numpy as np
import pandas as pd

from app.core.db import session_scope
from app.repositories import catalog as repo
from app.services import inventory

METRICS_PATH = Path(__file__).resolve().parents[2] / "eval" / "outputs" / "metrics.json"
_lock = threading.Lock()
_cache: dict = {}
_total: dict = {}


def load_metrics() -> dict:
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _load() -> dict:
    with session_scope() as s:
        prods = repo.all_products(s)
        fut = repo.future_matrix(s)
    df = pd.DataFrame(
        [
            {
                "stock_code": p.stock_code,
                "description": p.description,
                "abc_class": p.abc_class,
                "revenue_gbp": p.revenue_gbp,
                "unit_price_gbp": p.unit_price_gbp,
                "avg_weekly_12": p.avg_weekly_12,
                "std_weekly_26": p.std_weekly_26,
                "stock_on_hand": p.stock_on_hand,
            }
            for p in prods
        ]
    )
    f = pd.DataFrame(fut, columns=["stock_code", "week_start", "p50", "p10", "p90"])
    weeks = sorted(f["week_start"].unique())
    piv = {
        k: f.pivot(index="stock_code", columns="week_start", values=k).reindex(df["stock_code"])[weeks].to_numpy()
        for k in ("p50", "p10", "p90")
    }
    return {"products": df, "p50": piv["p50"], "p10": piv["p10"], "p90": piv["p90"], "weeks": [str(w) for w in weeks]}


def data(refresh: bool = False) -> dict:
    with _lock:
        if refresh or not _cache:
            _cache.clear()
            _cache.update(_load())
        return _cache


def reorder(service_level: float, lead_weeks: int, review_weeks: int) -> pd.DataFrame:
    d = data()
    return inventory.reorder_table(d["products"], d["p50"], service_level, lead_weeks, review_weeks)


def overview(service_level: float, lead_weeks: int, review_weeks: int) -> dict:
    m = load_metrics()
    t = reorder(service_level, lead_weeks, review_weeks)
    d = data()["products"]
    rev = d.groupby("abc_class")["revenue_gbp"].sum()
    h = m.get("horizon_12w", {})
    return {
        "mae_model": h.get("model", {}).get("overall", {}).get("mae"),
        "mae_baseline": h.get("baseline_ma4", {}).get("overall", {}).get("mae"),
        "to_reorder": int((t["status"] == "reorder").sum()),
        "watch": int((t["status"] == "watch").sum()),
        "products": len(t),
        "order_value_gbp": float(t.loc[t["status"] == "reorder", "order_value_gbp"].sum()),
        "revenue_a_gbp": float(rev.get("A", 0.0)),
        "revenue_total_gbp": float(rev.sum()),
        "abc_revenue": {k: float(rev.get(k, 0.0)) for k in "ABC"},
        "abc_counts": {k: int((d["abc_class"] == k).sum()) for k in "ABC"},
    }


def product_detail(code: str, service_level: float, lead_weeks: int, review_weeks: int) -> dict | None:
    with session_scope() as s:
        p = repo.get_product(s, code)
        if p is None:
            return None
        hist = repo.history(s, code)
        bt = repo.forecasts(s, code, "backtest")
        fu = repo.forecasts(s, code, "future")
    t = reorder(service_level, lead_weeks, review_weeks)
    row = t[t["stock_code"] == code].iloc[0]
    return {
        "stock_code": code,
        "description": p.description,
        "abc_class": p.abc_class,
        "revenue_gbp": p.revenue_gbp,
        "unit_price_gbp": p.unit_price_gbp,
        "stock_on_hand": p.stock_on_hand,
        "history": [(str(w), u) for w, u in hist],
        "backtest": [
            {
                "week": str(f.week_start),
                "p10": f.p10,
                "p50": f.p50,
                "p90": f.p90,
                "actual": f.actual,
                "baseline": f.baseline,
            }
            for f in bt
        ],
        "future": [{"week": str(f.week_start), "p10": f.p10, "p50": f.p50, "p90": f.p90} for f in fu],
        "reorder_point": float(row["reorder_point"]),
        "safety_stock": float(row["safety_stock"]),
        "order_qty": int(row["order_qty"]),
        "days_of_cover": None if not np.isfinite(row["days_of_cover"]) else float(row["days_of_cover"]),
        "status": row["status"],
    }


def set_stock(code: str, stock: int) -> bool:
    with session_scope() as s:
        ok = repo.set_stock(s, code, stock)
    if ok:
        data(refresh=True)
    return ok


def total_demand() -> dict:
    """Units per week summed over all products: history, the backtest window and the future forecast."""
    with _lock:
        if not _total:
            with session_scope() as s:
                hist = repo.total_history(s)
                bt = repo.total_forecasts(s, "backtest")
                fu = repo.total_forecasts(s, "future")
            _total.update(
                {
                    "history": [(str(w), u) for w, u in hist],
                    "backtest": [{"week": str(w), "p10": a, "p50": b, "p90": c} for w, a, b, c in bt],
                    "future": [{"week": str(w), "p10": a, "p50": b, "p90": c} for w, a, b, c in fu],
                }
            )
        return dict(_total)


def week_ending() -> str | None:
    """The last observed week's end date (the day before the first forecast week), for the dateline."""
    weeks = data()["weeks"]
    if not weeks:
        return None
    from datetime import date, timedelta

    return (date.fromisoformat(weeks[0]) - timedelta(days=1)).isoformat()


def search(q: str, limit: int = 20) -> list[dict]:
    d = data()["products"]
    q = q.strip().lower()
    m = (
        d
        if not q
        else d[
            d["stock_code"].str.lower().str.contains(q, regex=False)
            | d["description"].str.lower().str.contains(q, regex=False)
        ]
    )
    return m.head(limit)[["stock_code", "description", "abc_class"]].to_dict("records")
