"""Product search and the product page: history, forecast with range, and the inventory numbers."""

import asyncio

from nicegui import ui

from app.services import catalog
from app.ui import planning, theme
from app.ui.common import demand_chart
from app.ui.pages._table import KIND, LABEL


@ui.page("/products")
def products_page() -> None:
    with theme.page_shell("/products", "Products", "Search a product to see its forecast and reorder numbers"):
        options = {
            r["stock_code"]: f"{r['description'].title()} ({r['stock_code']}) · class {r['abc_class']}"
            for r in catalog.search("", 1000)
        }
        with ui.element("div").classes("cols2").style("margin-top:22px"):
            with ui.element("div"):
                theme.section_title(
                    "Find a product", f"{len(options)} products with at least 60 weeks of sales history"
                )
                ui.select(
                    options,
                    with_input=True,
                    label="Product name or code",
                    clearable=True,
                    on_change=lambda e: e.value and ui.navigate.to(f"/products/{e.value}"),
                ).props("outlined").classes("w-full").style("margin-top:12px")
            with ui.element("div"):
                theme.section_title("Top sellers by revenue")
                with ui.element("div").classes("w-full").style("margin-top:6px"):
                    for i, r in enumerate(catalog.search("", 8), 1):
                        ui.html(
                            f'<div class="rank"><span class="n">{i}</span>'
                            f'<a href="/products/{r["stock_code"]}">{r["description"].title()}</a>'
                            f'<span class="text2 t13">class {r["abc_class"]}</span></div>',
                            sanitize=False,
                        ).classes("w-full")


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
        ui.link("← All products", "/products").classes("t14 accent-text").style("margin-top:14px")
        with ui.row().classes("w-full items-baseline justify-between gap-3"):
            ui.html(
                f'<h2 class="serif" style="font-size:30px;margin:6px 0 0;font-weight:600">{d["description"].title()}</h2>',
                sanitize=False,
            )
            ui.html(theme.status_html(LABEL[d["status"]], KIND[d["status"]]), sanitize=False)
        ui.label(f"Code {code} · class {d['abc_class']} · unit price £{d['unit_price_gbp']:.2f}").classes("t15 text2")

        @ui.refreshable
        def numbers() -> None:
            dd = catalog.product_detail(code, *planning.current())
            cover = dd["days_of_cover"]
            theme.figures(
                [
                    {
                        "label": "Stock on hand",
                        "value": f"{dd['stock_on_hand']:,}",
                        "unit": "units",
                        "tooltip": "Simulated: the dataset has no stock levels",
                    },
                    {
                        "label": "Reorder point",
                        "value": f"{dd['reorder_point']:,.0f}",
                        "unit": "units",
                        "tooltip": "Order when stock falls to this level",
                    },
                    {
                        "label": "Safety stock",
                        "value": f"{dd['safety_stock']:,.0f}",
                        "unit": "units",
                        "tooltip": "Buffer for demand that is higher than forecast",
                    },
                    {
                        "label": "Suggested order",
                        "value": f"{dd['order_qty']:,}",
                        "unit": "units",
                        "caption": "" if dd["order_qty"] else "No order needed",
                        "alert": bool(dd["order_qty"]),
                    },
                    {
                        "label": "Days of cover",
                        "value": "n/a" if cover is None else f"{cover:,.0f}",
                        "caption": "at the forecast rate for 4 weeks",
                    },
                ]
            )

        with ui.element("div").classes("desk"):
            ui.label("Planning").classes("smallcaps")
            planning.controls(numbers.refresh)
        numbers()
        with theme.section("Weekly demand", "Last 52 weeks of sales, a 12-week backtest, then the next 10 weeks"):
            theme.themed_chart(
                lambda: demand_chart(d["history"], d["backtest"], d["future"], unit_name="Units per week"),
                height="380px",
            )
            theme.source(
                "Source: UCI Online Retail II. Model: gradient boosting (LightGBM). Shaded band: 10th to 90th percentile."
            )
        with theme.section("Update stock", "Enter the units in the warehouse today; the reorder numbers recalculate"):
            with ui.row().classes("items-end gap-3").style("margin-top:10px"):
                stock = ui.number(
                    "Stock on hand (units)", value=d["stock_on_hand"], min=0, max=10_000_000, precision=0, format="%d"
                ).props("outlined dense")

                async def save() -> None:
                    ok = await asyncio.to_thread(catalog.set_stock, code, int(stock.value or 0))
                    ui.notify("Stock updated" if ok else "Could not update stock", type=None)
                    numbers.refresh()

                theme.button("Save stock", on_click=save)
        theme.notes(
            [
                "The shaded band is a little narrow: in the backtest it held 69% of actual weeks, not 80%.",
                "Stock on hand is simulated and editable here; the sales history and the forecast are real.",
                "Reorder point = forecast demand over the lead time plus safety stock; see the Reorder page for every formula.",
            ]
        )
