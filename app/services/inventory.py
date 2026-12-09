"""Inventory rules: safety stock, reorder point, order quantity and ABC classes. Pure functions, no I/O."""

from math import ceil, sqrt
from statistics import NormalDist

import numpy as np
import pandas as pd

SERVICE_LEVELS = {0.90: "90%", 0.95: "95%", 0.975: "97.5%", 0.99: "99%"}
FORMULAS = {
    "safety_stock": "safety stock = z x sigma(weekly demand) x sqrt(lead time in weeks)",
    "reorder_point": "reorder point = forecast demand over the lead time + safety stock",
    "order_qty": "order quantity = max(0, forecast over lead time + review period + safety stock - stock on hand)",
}


def z_for(service_level: float) -> float:
    return NormalDist().inv_cdf(service_level)


def reorder_table(
    products: pd.DataFrame, forecast_p50: np.ndarray, service_level: float, lead_weeks: int, review_weeks: int
) -> pd.DataFrame:
    """products: columns stock_code, description, abc_class, std_weekly_26, stock_on_hand, unit_price_gbp.
    forecast_p50: (n_products, horizon) median forecast per future week, rows aligned with products."""
    horizon = forecast_p50.shape[1]
    lead = max(1, min(lead_weeks, horizon))
    span = max(lead, min(lead_weeks + review_weeks, horizon))
    z = z_for(service_level)
    df = products.copy().reset_index(drop=True)
    df["safety_stock"] = z * df["std_weekly_26"] * sqrt(lead)
    demand_lead = forecast_p50[:, :lead].sum(axis=1)
    df["forecast_lead"] = demand_lead
    df["reorder_point"] = demand_lead + df["safety_stock"]
    target = forecast_p50[:, :span].sum(axis=1) + df["safety_stock"]
    df["order_qty"] = np.maximum(0, np.ceil(target - df["stock_on_hand"])).astype(int)
    weekly_next4 = forecast_p50[:, :4].mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cover = np.where(weekly_next4 > 0, df["stock_on_hand"] / (weekly_next4 / 7.0), np.inf)
    df["days_of_cover"] = cover
    df["status"] = np.where(
        df["stock_on_hand"] <= df["reorder_point"],
        "reorder",
        np.where(df["stock_on_hand"] <= 1.5 * df["reorder_point"], "watch", "ok"),
    )
    df["order_value_gbp"] = df["order_qty"] * df["unit_price_gbp"]
    return df


def abc_classes(revenue: pd.Series) -> pd.Series:
    """A = products making the first 80% of revenue, B = next 15%, C = last 5%.

    A product is classed by the revenue share *before* it is added, so the product that crosses a line stays in the upper class.
    """
    order = revenue.sort_values(ascending=False)
    before = order.cumsum().shift(fill_value=0.0) / order.sum()
    cls = pd.Series(np.where(before < 0.80, "A", np.where(before < 0.95, "B", "C")), index=order.index)
    return cls.reindex(revenue.index)


def weeks_of_cover(stock: float, weekly_demand: float) -> float:
    return ceil(stock / weekly_demand * 10) / 10 if weekly_demand > 0 else float("inf")
