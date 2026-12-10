"""Overview: a generated lede, three figures, total demand with the forecast, and the reorder table."""

from nicegui import ui

from app.services import catalog
from app.ui import planning, theme
from app.ui.common import demand_chart
from app.ui.pages import _table


def lede_text(o: dict, m: dict) -> str:
    """One or two sentences built from real numbers with a template. No language model."""
    share = 100 * o["revenue_a_gbp"] / o["revenue_total_gbp"]
    first = (
        f"{o['to_reorder']} of {o['products']} products need reordering this week, an order worth "
        f"£{o['order_value_gbp']:,.0f}, and {o['watch']} more are on watch."
    )
    if o["mae_model"] and o["mae_baseline"]:
        gain = 100 * (o["mae_baseline"] - o["mae_model"]) / o["mae_baseline"]
        second = (
            f" Over the last 12 weeks the forecast beat a 4-week average by {gain:.0f}% "
            f"({o['mae_model']:.1f} against {o['mae_baseline']:.1f} units of error), "
            f"and the {o['abc_counts']['A']} A products carry {share:.0f}% of revenue."
        )
    else:
        second = f" The {o['abc_counts']['A']} A products carry {share:.0f}% of revenue."
    return first + second


@ui.page("/")
def overview_page() -> None:
    with theme.page_shell("/", "Overview", "Demand forecasts turned into reorder decisions"):
        m = catalog.load_metrics()

        @ui.refreshable
        def content() -> None:
            o = catalog.overview(*planning.current())
            ui.label(lede_text(o, m)).classes("lede")
            theme.figures(
                [
                    {
                        "label": "To reorder now",
                        "value": f"{o['to_reorder']}",
                        "unit": f"of {o['products']}",
                        "caption": f"{o['watch']} more on watch",
                        "tooltip": "Stock on hand is at or below the reorder point",
                        "alert": True,
                    },
                    {
                        "label": "Order value now",
                        "value": f"£{o['order_value_gbp']:,.0f}",
                        "caption": "suggested quantity × average unit price",
                        "tooltip": "For products to reorder now",
                    },
                    {
                        "label": "Forecast error, 12 weeks",
                        "value": f"{o['mae_model']:.1f}" if o["mae_model"] else "n/a",
                        "unit": "units",
                        "caption": f"4-week average: {o['mae_baseline']:.1f}" if o["mae_baseline"] else "",
                        "tooltip": "MAE: average absolute error per product per week, forecast 12 weeks ahead",
                    },
                ]
            )

        with ui.element("div").classes("desk"):
            ui.label("Planning").classes("smallcaps")
            planning.controls(lambda: (content.refresh(), table.refresh()))
        content()

        sec = theme.section("Total weekly demand", "All 400 products, last 52 weeks and the next 10")
        with sec:
            t = catalog.total_demand()
            theme.themed_chart(
                lambda: demand_chart(
                    t["history"],
                    t["backtest"],
                    t["future"],
                    unit_name="Thousand units per week",
                    divisor=1000,
                    show_band=False,
                ),
                height="360px",
            )
            theme.source(
                "Source: UCI Online Retail II. Model: gradient boosting (LightGBM). Sum of the 400 product forecasts."
            )

        @ui.refreshable
        def table() -> None:
            _table.table(status="reorder", limit=12, height="480px", page_size=12)

        sec = theme.section("Reorder first", "Biggest orders needed now. Select a row to open the product.")
        with sec:
            with ui.row().classes("w-full justify-end").style("margin-top:-34px; margin-bottom:6px"):
                theme.button("Full reorder list →", on_click=lambda: ui.navigate.to("/reorder"), kind="ghost")
            table()

        theme.notes(
            [
                "Stock levels are simulated: the dataset records sales, not inventory. Forecasts and the sales history are real data.",
                "Ranges are shown on each product page, not here: adding the ranges of 400 products would overstate the range of the total.",
                "The dashed line left of the rule is the backtest: the model forecasting 12 weeks it never saw. Right of the rule is the live forecast.",
            ]
        )
