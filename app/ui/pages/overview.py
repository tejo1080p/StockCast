"""Overview: forecast quality, how many products need ordering now, and the reorder table."""

from nicegui import ui

from app.services import catalog
from app.ui import planning, theme
from app.ui.pages import _table


@ui.page("/")
def overview_page() -> None:
    with theme.page_shell("/", "Overview", "Demand forecasts turned into reorder decisions"):

        @ui.refreshable
        def content() -> None:
            o = catalog.overview(*planning.current())
            share = 100 * o["revenue_a_gbp"] / o["revenue_total_gbp"]
            with ui.row().classes("w-full gap-3 no-wrap max-sm:flex-wrap"):
                for label, val, kw in (
                    (
                        "Forecast error (12 weeks)",
                        o["mae_model"],
                        dict(
                            decimals=1,
                            suffix=" units",
                            sub=f"vs 4-week average {o['mae_baseline']:.1f}",
                            tooltip="MAE: average absolute error in units per product per week, forecast 12 weeks ahead",
                        ),
                    ),
                    (
                        "Products to reorder now",
                        o["to_reorder"],
                        dict(
                            sub=f"{o['watch']} more on watch of {o['products']}",
                            tooltip="Stock on hand is at or below the reorder point",
                        ),
                    ),
                    (
                        "Order value now",
                        o["order_value_gbp"],
                        dict(
                            prefix="£",
                            sub="for products to reorder now",
                            tooltip="Suggested quantity x average unit price",
                        ),
                    ),
                    (
                        "Revenue in A products",
                        o["revenue_a_gbp"],
                        dict(
                            prefix="£",
                            sub=f"{share:.0f}% of revenue from {o['abc_counts']['A']} products",
                            tooltip="A = the products that make the first 80% of revenue",
                        ),
                    ),
                ):
                    with ui.element("div").style("flex:1 1 0; min-width:170px"):
                        theme.stat_card(label, val, **kw)
            with ui.card().classes("card w-full gap-2"):
                with ui.row().classes("w-full items-center justify-between"):
                    theme.section_title("Reorder first", "Biggest orders needed now. Select a row to open the product.")
                    ui.button("Open full list", on_click=lambda: ui.navigate.to("/reorder")).props("flat no-caps")
                _table.table(status="reorder", limit=15, height="480px", page_size=10)

        with ui.card().classes("card w-full"):
            planning.controls(content.refresh)
        content()
        ui.label(
            "Stock levels are simulated: the dataset records sales, not inventory. Forecasts and the history are real data."
        ).classes("t12 text2")
