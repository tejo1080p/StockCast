"""ABC analysis: a few products make most of the revenue."""

from nicegui import ui

from app.services import catalog
from app.ui import theme


def _bars(o: dict) -> dict:
    c = theme.chart_colors()
    keys = ["A", "B", "C"]
    tot = o["revenue_total_gbp"]
    ch = theme.base_chart("", "Share of revenue (%)")
    ch["xAxis"]["data"] = [f"Class {k}\n{o['abc_counts'][k]} products" for k in keys]
    ch["yAxis"]["max"] = 100
    ch["legend"]["show"] = False
    ch["series"] = [
        {
            "type": "bar",
            "barMaxWidth": 70,
            "data": [
                {
                    "value": round(100 * o["abc_revenue"][k] / tot, 1),
                    "itemStyle": {"color": c["accent"] if k == "A" else "#64748B"},
                }
                for k in keys
            ],
            "label": {"show": True, "position": "top", "formatter": "{c}%", "color": c["text"]},
        }
    ]
    return ch


def _pareto() -> dict:
    c = theme.chart_colors()
    d = catalog.data()["products"].sort_values("revenue_gbp", ascending=False)
    cum = (d["revenue_gbp"].cumsum() / d["revenue_gbp"].sum() * 100).round(1).tolist()
    ch = theme.base_chart("Products ranked by revenue", "Cumulative share of revenue (%)")
    ch["xAxis"]["data"] = list(range(1, len(cum) + 1))
    ch["xAxis"]["axisLabel"] = {**ch["xAxis"]["axisLabel"], "interval": 49}
    ch["yAxis"]["max"] = 100
    ch["legend"]["show"] = False
    ch["series"] = [
        {
            "type": "line",
            "data": cum,
            "showSymbol": False,
            "lineStyle": {"width": 2.5, "color": c["accent"]},
            "markLine": {
                "silent": True,
                "symbol": "none",
                "lineStyle": {"type": "dashed", "color": c["text2"]},
                "label": {"color": c["text2"], "fontSize": 10},
                "data": [{"yAxis": 80, "label": {"formatter": "80%"}}, {"yAxis": 95, "label": {"formatter": "95%"}}],
            },
        }
    ]
    return ch


@ui.page("/abc")
def abc_page() -> None:
    with theme.page_shell(
        "/abc", "ABC analysis", "Where the revenue comes from, and why forecast accuracy matters most for A products"
    ):
        o = catalog.overview(0.95, 2, 1)
        with ui.row().classes("w-full gap-6 no-wrap max-md:flex-wrap"):
            with ui.card().classes("card gap-2").style("flex:1 1 360px; min-width:0"):
                theme.section_title("Revenue by class", "A = first 80% of revenue, B = next 15%, C = last 5%")
                theme.themed_chart(lambda: _bars(o), height="340px")
            with ui.card().classes("card gap-2").style("flex:1 1 360px; min-width:0"):
                theme.section_title("Concentration curve", "A small share of products carries most of the revenue")
                theme.themed_chart(_pareto, height="340px")
        with ui.card().classes("card w-full gap-1"):
            theme.section_title("How to use it")
            ui.label(
                "A products: keep a high service level and review often. B products: standard rules. "
                "C products: order in bigger batches less often, or drop the slowest ones."
            ).classes("t14")
            ui.label(
                f"Revenue is counted over the whole history in the {sum(o['abc_counts'].values())} products kept (the top products by revenue, 55% of all revenue in the dataset)."
            ).classes("t12 text2")
