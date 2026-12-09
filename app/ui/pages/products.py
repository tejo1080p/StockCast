"""Product search and the product page: history, forecast with range, and the inventory numbers."""

import asyncio

from nicegui import ui

from app.services import catalog
from app.ui import planning, theme
from app.ui.pages._table import KIND, LABEL


def _chart(d: dict) -> dict:
    c = theme.chart_colors()
    hist = d["history"][-52:]
    bt, fu = d["backtest"], d["future"]
    weeks = [w for w, _ in hist] + [f["week"] for f in fu]
    n_fut = len(fu)
    bt_by = {b["week"]: b for b in bt}
    hist_weeks = [w for w, _ in hist]
    actual = [u for _, u in hist] + [None] * n_fut
    fc = [bt_by[w]["p50"] if w in bt_by else None for w in hist_weeks] + [f["p50"] for f in fu]
    lo = [bt_by[w]["p10"] if w in bt_by else None for w in hist_weeks] + [f["p10"] for f in fu]
    hi = [bt_by[w]["p90"] if w in bt_by else None for w in hist_weeks] + [f["p90"] for f in fu]
    band = [None if a is None else round(b - a, 1) for a, b in zip(lo, hi, strict=True)]
    first_bt = hist_weeks.index(bt[0]["week"]) if bt and bt[0]["week"] in hist_weeks else None
    o = theme.base_chart("Week starting", "Units per week")
    o["xAxis"]["data"] = weeks
    o["xAxis"]["axisLabel"] = {**o["xAxis"]["axisLabel"], "formatter": "{value}", "hideOverlap": True}
    o["legend"] = {
        "show": True,
        "bottom": 0,
        "data": ["Actual sales", "Forecast", "10th to 90th percentile"],
        "textStyle": {"color": c["text2"]},
    }
    o["grid"]["bottom"] = 56
    series = [
        {
            "name": "10th",
            "type": "line",
            "data": lo,
            "stack": "range",
            "lineStyle": {"opacity": 0},
            "symbol": "none",
            "silent": True,
        },
        {
            "name": "10th to 90th percentile",
            "type": "line",
            "data": band,
            "stack": "range",
            "lineStyle": {"opacity": 0},
            "symbol": "none",
            "areaStyle": {"color": c["accent"], "opacity": 0.18},
        },
        {
            "name": "Actual sales",
            "type": "line",
            "data": actual,
            "showSymbol": False,
            "lineStyle": {"width": 2, "color": "#94A3B8"},
            "itemStyle": {"color": "#94A3B8"},
        },
        {
            "name": "Forecast",
            "type": "line",
            "data": fc,
            "showSymbol": False,
            "lineStyle": {"width": 2.5, "color": c["accent"]},
            "itemStyle": {"color": c["accent"]},
        },
    ]
    if first_bt is not None:
        series[3]["markLine"] = {
            "silent": True,
            "symbol": "none",
            "lineStyle": {"color": c["text2"], "type": "dashed"},
            "label": {
                "formatter": "forecast starts here (backtest)",
                "color": c["text2"],
                "fontSize": 10,
                "position": "insideEndTop",
            },
            "data": [{"xAxis": hist_weeks[first_bt]}],
        }
    o["series"] = series
    return o


@ui.page("/products")
def products_page() -> None:
    with theme.page_shell("/products", "Products", "Search a product to see its forecast and reorder numbers"):
        options = {
            r["stock_code"]: f"{r['description'].title()} ({r['stock_code']}) · class {r['abc_class']}"
            for r in catalog.search("", 1000)
        }
        with ui.card().classes("card w-full gap-2"):
            theme.section_title("Find a product", f"{len(options)} products with at least 60 weeks of sales history")
            ui.select(
                options,
                with_input=True,
                label="Product name or code",
                clearable=True,
                on_change=lambda e: e.value and ui.navigate.to(f"/products/{e.value}"),
            ).props("outlined").classes("w-full max-w-xl")
        with ui.card().classes("card w-full gap-1"):
            theme.section_title("Top sellers by revenue")
            for r in catalog.search("", 8):
                ui.link(f"{r['description'].title()} ({r['stock_code']})", f"/products/{r['stock_code']}").classes(
                    "t14"
                )


@ui.page("/products/{code}")
def product_page(code: str) -> None:
    with theme.page_shell("/products", "Product", "Past sales, forecast and inventory numbers"):
        d = catalog.product_detail(code, *planning.current())
        if d is None:
            theme.empty_state(
                "That product is not in the catalogue.",
                "Back to search",
                lambda: ui.navigate.to("/products"),
                icon="search_off",
            )
            return
        ui.link("All products", "/products").classes("t14")
        with ui.row().classes("w-full items-center justify-between gap-3"):
            with ui.column().classes("gap-0"):
                ui.label(d["description"].title()).classes("t24 w600")
                ui.label(f"Code {code} · class {d['abc_class']} · unit price £{d['unit_price_gbp']:.2f}").classes(
                    "t14 text2"
                )
            theme.pill(LABEL[d["status"]], KIND[d["status"]])

        @ui.refreshable
        def numbers() -> None:
            dd = catalog.product_detail(code, *planning.current())
            with ui.row().classes("w-full gap-3 no-wrap max-sm:flex-wrap"):
                for label, val, kw in (
                    (
                        "Stock on hand",
                        dd["stock_on_hand"],
                        dict(suffix=" units", tooltip="Simulated: the dataset has no stock levels"),
                    ),
                    (
                        "Reorder point",
                        dd["reorder_point"],
                        dict(suffix=" units", tooltip="Order when stock falls to this level"),
                    ),
                    (
                        "Safety stock",
                        dd["safety_stock"],
                        dict(suffix=" units", tooltip="Buffer for demand that is higher than forecast"),
                    ),
                    (
                        "Suggested order",
                        dd["order_qty"],
                        dict(suffix=" units", sub="" if dd["order_qty"] else "No order needed"),
                    ),
                    ("Days of cover", dd["days_of_cover"], dict(sub="at the forecast rate for 4 weeks")),
                ):
                    with ui.element("div").style("flex:1 1 0; min-width:140px"):
                        theme.stat_card(label, val, **kw)

        with ui.card().classes("card w-full"):
            planning.controls(numbers.refresh)
        numbers()
        with ui.card().classes("card w-full gap-2"):
            theme.section_title("Weekly demand", "Last 52 weeks of sales, a 12-week backtest, then the next 10 weeks")
            theme.themed_chart(lambda: _chart(d), height="380px")
            ui.label(
                "Shaded band: 10th to 90th percentile. It is a little narrow; in the backtest it held 69% of actual weeks, not 80%."
            ).classes("t12 text2")
        with ui.card().classes("card w-full gap-2"):
            theme.section_title(
                "Update stock", "Enter the units in the warehouse today; the reorder numbers recalculate"
            )
            with ui.row().classes("items-end gap-3"):
                stock = ui.number(
                    "Stock on hand (units)", value=d["stock_on_hand"], min=0, max=10_000_000, precision=0, format="%d"
                ).props("outlined dense")

                async def save() -> None:
                    ok = await asyncio.to_thread(catalog.set_stock, code, int(stock.value or 0))
                    ui.notify(
                        "Stock updated" if ok else "Could not update stock", type="positive" if ok else "negative"
                    )
                    numbers.refresh()

                ui.button("Save stock", on_click=save).props("unelevated no-caps color=primary")
