"""Feature building shared by training and forecasting. All features for week t use only weeks before t."""

import numpy as np
import pandas as pd

LAGS = (1, 2, 4, 8, 52)
WINDOWS = (4, 8, 12)
FEATURES = (
    [f"lag_{k}" for k in LAGS]
    + [f"roll_mean_{w}" for w in WINDOWS]
    + [f"roll_std_{w}" for w in WINDOWS]
    + ["lag_52_win", "yoy_ratio", "level_vs_mean"]
    + ["week_of_year", "month", "peak_season", "prod_mean", "prod_std", "prod_zero_share", "weeks_since_start"]
)
MIN_HISTORY = 12  # first week we can build all rolling features for


def season_flags(week_start: pd.Timestamp) -> tuple[int, int, int]:
    woy = int(week_start.isocalendar().week)
    return woy, int(week_start.month), int(woy >= 44 or woy <= 1)  # Nov to the new year: gift season


def features_at(
    units: np.ndarray, t: int, week_start: pd.Timestamp, stats: dict, first_week: np.ndarray
) -> pd.DataFrame:
    """units: (products, weeks) array; columns >= t are ignored. stats: per-product arrays from the training window."""
    n = units.shape[0]
    cols: dict[str, np.ndarray] = {}
    for k in LAGS:
        cols[f"lag_{k}"] = units[:, t - k] if t - k >= 0 else np.full(n, np.nan)
    for w in WINDOWS:
        win = units[:, max(0, t - w) : t]
        cols[f"roll_mean_{w}"] = win.mean(axis=1)
        cols[f"roll_std_{w}"] = win.std(axis=1)
    # same season last year: average of the 7 weeks centred on t-52 (robust to a lumpy single week)
    if t - 55 >= 0:
        cols["lag_52_win"] = units[:, t - 55 : t - 48].mean(axis=1)
        prev8 = units[:, t - 60 : t - 52].mean(axis=1) if t - 60 >= 0 else np.full(n, np.nan)
        cols["yoy_ratio"] = (units[:, max(0, t - 8) : t].mean(axis=1) + 1.0) / (prev8 + 1.0)
    else:
        cols["lag_52_win"] = np.full(n, np.nan)
        cols["yoy_ratio"] = np.full(n, np.nan)
    cols["level_vs_mean"] = (units[:, max(0, t - 4) : t].mean(axis=1) + 1.0) / (stats["mean"] + 1.0)
    woy, month, peak = season_flags(week_start)
    cols["week_of_year"] = np.full(n, woy)
    cols["month"] = np.full(n, month)
    cols["peak_season"] = np.full(n, peak)
    cols["prod_mean"] = stats["mean"]
    cols["prod_std"] = stats["std"]
    cols["prod_zero_share"] = stats["zero_share"]
    cols["weeks_since_start"] = t - first_week
    return pd.DataFrame(cols)[FEATURES]


def product_stats(units: np.ndarray, upto: int) -> dict:
    """Per-product statistics computed only on weeks < upto (the training window)."""
    w = units[:, :upto]
    return {"mean": w.mean(axis=1), "std": w.std(axis=1), "zero_share": (w == 0).mean(axis=1)}
