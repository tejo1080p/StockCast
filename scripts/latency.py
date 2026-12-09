"""Timing of the planner's recalculation (400 products) and a product page query, against the configured database."""

import json
import statistics
import time
from pathlib import Path

from app.services import catalog


def timed(fn, n=50):
    fn()
    xs = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    return {"median_ms": round(statistics.median(xs), 2), "p95_ms": round(xs[int(n * 0.95)], 2)}


catalog.data()
code = catalog.data()["products"].iloc[0]["stock_code"]
out = {
    "reorder_recalculation_400_products": timed(lambda: catalog.reorder(0.95, 2, 1), 200),
    "product_detail_db_query": timed(lambda: catalog.product_detail(code, 0.95, 2, 1), 20),
}
Path("eval/outputs/latency.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out))
