"""Thin HTTP layer: validate input, call a service, return a schema."""

import asyncio
import csv
import io

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from app.core.ratelimit import limiter
from app.schemas.api import Planning, ReorderRow, StockUpdate
from app.services import catalog, inventory

router = APIRouter(prefix="/api/v1")


def planning(
    service_level: float = Query(0.95, ge=0.5, le=0.999),
    lead_time_weeks: int = Query(2, ge=1, le=8),
    review_weeks: int = Query(1, ge=0, le=2),
) -> Planning:
    return Planning(service_level=service_level, lead_time_weeks=lead_time_weeks, review_weeks=review_weeks)


def _rows(p: Planning, status: str | None = None) -> list[dict]:
    t = catalog.reorder(p.service_level, p.lead_time_weeks, p.review_weeks)
    if status:
        t = t[t["status"] == status]
    t = t.assign(_o=t["status"].map({"reorder": 0, "watch": 1, "ok": 2})).sort_values(
        ["_o", "order_value_gbp"], ascending=[True, False]
    )
    t = t.drop(columns="_o")
    out = t.assign(days_of_cover=t["days_of_cover"].replace([np.inf], np.nan)).replace({np.nan: None})
    return out.to_dict("records")


@router.get("/overview", tags=["planning"], summary="Headline numbers for the planner")
async def overview(p: Planning = Depends(planning)) -> dict:
    return await asyncio.to_thread(catalog.overview, p.service_level, p.lead_time_weeks, p.review_weeks)


@router.get(
    "/reorder",
    response_model=list[ReorderRow],
    tags=["planning"],
    summary="Products with stock level and suggested order",
)
async def reorder(
    p: Planning = Depends(planning), status: str | None = Query(None, pattern="^(reorder|watch|ok)$")
) -> list[dict]:
    return await asyncio.to_thread(_rows, p, status)


@router.get("/reorder.csv", tags=["planning"], summary="Export the reorder list as CSV")
async def reorder_csv(p: Planning = Depends(planning)) -> StreamingResponse:
    rows = await asyncio.to_thread(_rows, p, "reorder")
    buf = io.StringIO()
    cols = [
        "stock_code",
        "description",
        "abc_class",
        "stock_on_hand",
        "reorder_point",
        "safety_stock",
        "order_qty",
        "order_value_gbp",
    ]
    w = csv.writer(buf)
    w.writerow(cols)
    for r in rows:
        w.writerow([round(r[c], 1) if isinstance(r[c], float) else r[c] for c in cols])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=reorder_list.csv"},
    )


@router.get("/products", tags=["products"], summary="Search products by code or description")
def products(q: str = Query("", max_length=60)) -> list[dict]:
    return catalog.search(q)


@router.get("/products/{code}", tags=["products"], summary="History, forecast with range, and inventory numbers")
async def product(code: str, p: Planning = Depends(planning)) -> dict:
    d = await asyncio.to_thread(catalog.product_detail, code, p.service_level, p.lead_time_weeks, p.review_weeks)
    if d is None:
        raise HTTPException(404, "Unknown product")
    return d


@router.put("/products/{code}/stock", tags=["products"], summary="Set the current stock of a product")
@limiter.limit("30/minute")
async def set_stock(request: Request, code: str, body: StockUpdate) -> dict:
    if not await asyncio.to_thread(catalog.set_stock, code, body.stock_on_hand):
        raise HTTPException(404, "Unknown product")
    return {"ok": True}


@router.get("/abc", tags=["planning"], summary="Revenue and product counts by ABC class")
async def abc() -> dict:
    o = await asyncio.to_thread(catalog.overview, 0.95, 2, 1)
    return {
        "revenue_gbp": o["abc_revenue"],
        "products": o["abc_counts"],
        "rule": "A = first 80% of revenue, B = next 15%, C = last 5%",
    }


@router.get("/model/metrics", tags=["model"], summary="Backtest metrics on the last 12 weeks")
def model_metrics() -> dict:
    m = catalog.load_metrics()
    if not m:
        raise HTTPException(404, "Metrics not available")
    return m


@router.get("/formulas", tags=["planning"], summary="The inventory formulas used")
def formulas() -> dict:
    return inventory.FORMULAS
