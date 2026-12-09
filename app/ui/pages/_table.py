"""The reorder table shared by the overview and the reorder page."""

from nicegui import ui

from app.services import catalog
from app.ui import planning, theme

KIND = {"reorder": "danger", "watch": "warning", "ok": "success"}
LABEL = {"reorder": "Reorder now", "watch": "Watch", "ok": "OK"}


def rows(status: str | None = None, limit: int | None = None) -> list[dict]:
    t = catalog.reorder(*planning.current())
    if status:
        t = t[t["status"] == status]
    t = t.assign(_o=t["status"].map({"reorder": 0, "watch": 1, "ok": 2})).sort_values(
        ["_o", "order_value_gbp"], ascending=[True, False]
    )
    if limit:
        t = t.head(limit)
    out = []
    for r in t.itertuples():
        cover = None if r.days_of_cover == float("inf") else round(float(r.days_of_cover))
        out.append(
            {
                "code": r.stock_code,
                "product": r.description.title(),
                "abc": r.abc_class,
                "stock": int(r.stock_on_hand),
                "rop": round(float(r.reorder_point)),
                "qty": int(r.order_qty),
                "cover": cover,
                "status": theme.pill_html(LABEL[r.status], KIND[r.status]),
                "value": round(float(r.order_value_gbp)),
            }
        )
    return out


COLUMNS = [
    {"headerName": "Product", "field": "product", "minWidth": 230, "flex": 3},
    {"headerName": "Class", "field": "abc", "maxWidth": 80},
    {
        "headerName": "Stock",
        "field": "stock",
        "numeric": True,
        "valueFormatter": "value == null ? 'n/a' : value.toLocaleString('en-GB')",
        "minWidth": 90,
    },
    {
        "headerName": "Reorder point",
        "field": "rop",
        "numeric": True,
        "valueFormatter": "value == null ? 'n/a' : value.toLocaleString('en-GB')",
        "minWidth": 130,
    },
    {
        "headerName": "Suggested order",
        "field": "qty",
        "numeric": True,
        "valueFormatter": "value == null ? 'n/a' : value.toLocaleString('en-GB')",
        "minWidth": 150,
    },
    {
        "headerName": "Days of cover",
        "field": "cover",
        "numeric": True,
        "valueFormatter": "value == null ? 'n/a' : value.toLocaleString('en-GB')",
        "minWidth": 130,
    },
    {
        "headerName": "Order value (£)",
        "field": "value",
        "numeric": True,
        "minWidth": 140,
        "valueFormatter": "value.toLocaleString('en-GB')",
    },
    {"headerName": "Status", "field": "status", "minWidth": 130, "maxWidth": 160},
]


def table(status: str | None = None, limit: int | None = None, height: str = "520px", page_size: int = 15):
    data = rows(status, limit)
    if not data:
        return theme.empty_state("No products match. Try a different filter or lower the lead time.", icon="inventory")
    return theme.aggrid(
        data,
        [dict(c, filter=False) for c in COLUMNS],
        height=height,
        html_cols=[7],
        page_size=page_size,
        on_row_click=lambda d: ui.navigate.to(f"/products/{d['code']}"),
    )
