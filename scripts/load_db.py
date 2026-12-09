"""Load products, weekly sales and forecasts from artifacts/forecast.joblib into Postgres.

Run after training: python -m scripts.load_db
The dataset has no stock levels, so current stock is simulated (seeded): weeks of cover drawn uniformly from 1 to 12.
"""

import datetime as dt

import joblib
import numpy as np
from sqlalchemy import delete

from app.core.db import session_scope
from app.models import Forecast, Product, WeeklySale

SEED = 42


def main() -> None:
    b = joblib.load("artifacts/forecast.joblib")
    codes, U, rev, meta = b["codes"], b["units"], b["revenue"], b["meta"]
    weeks = [dt.date.fromisoformat(w) for w in b["weeks"]]
    rng = np.random.default_rng(SEED)
    cover = rng.uniform(1, 12, len(codes))
    with session_scope() as s:
        for tbl in (Forecast, WeeklySale, Product):
            s.execute(delete(tbl))
        for i, code in enumerate(codes):
            avg12 = float(U[i, -12:].mean())
            tot_units = float(U[i].sum())
            s.add(
                Product(
                    stock_code=code,
                    description=str(meta.loc[i, "description"])[:200],
                    abc_class=str(b["abc_full"][i]),
                    revenue_gbp=float(rev[i].sum()),
                    unit_price_gbp=float(rev[i].sum() / tot_units) if tot_units else 0.0,
                    avg_weekly_12=avg12,
                    std_weekly_26=float(U[i, -26:].std()),
                    stock_on_hand=int(round(avg12 * cover[i])),
                )
            )
        s.flush()
        rows = [
            WeeklySale(stock_code=c, week_start=weeks[j], units=int(U[i, j]))
            for i, c in enumerate(codes)
            for j in range(int(b["first_week"][i]), len(weeks))
        ]
        s.add_all(rows)
        bt, fu = b["backtest"], b["future"]
        fr = []
        for i, c in enumerate(codes):
            for h, w in enumerate(bt["weeks"]):
                fr.append(
                    Forecast(
                        stock_code=c,
                        kind="backtest",
                        week_start=dt.date.fromisoformat(w),
                        p10=float(bt["p10"][i, h]),
                        p50=float(bt["p50"][i, h]),
                        p90=float(bt["p90"][i, h]),
                        actual=float(bt["actual"][i, h]),
                        baseline=float(bt["baseline"][i, h]),
                    )
                )
            for h, w in enumerate(fu["weeks"]):
                fr.append(
                    Forecast(
                        stock_code=c,
                        kind="future",
                        week_start=dt.date.fromisoformat(w),
                        p10=float(fu["p10"][i, h]),
                        p50=float(fu["p50"][i, h]),
                        p90=float(fu["p90"][i, h]),
                    )
                )
        s.add_all(fr)
    print(f"loaded {len(codes)} products, {len(rows)} weekly rows, {len(fr)} forecast rows")


if __name__ == "__main__":
    main()
