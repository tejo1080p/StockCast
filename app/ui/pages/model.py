"""Model page: how the forecast was built and judged on the last 12 weeks."""

from nicegui import ui

from app.services.catalog import load_metrics
from app.ui import theme


def _horizon(m: dict) -> dict:
    c = theme.chart_colors()
    o = theme.base_chart("Weeks ahead", "MAE (units per product)")
    o["xAxis"]["data"] = list(range(1, len(m["mae_by_horizon_week"]["model"]) + 1))
    o["legend"] = {"show": True, "bottom": 0, "textStyle": {"color": c["text2"]}}
    o["grid"]["bottom"] = 56
    o["series"] = [
        {
            "name": "LightGBM model",
            "type": "line",
            "data": m["mae_by_horizon_week"]["model"],
            "lineStyle": {"width": 2.5, "color": c["accent"]},
            "itemStyle": {"color": c["accent"]},
        },
        {
            "name": "4-week average",
            "type": "line",
            "data": m["mae_by_horizon_week"]["baseline_ma4"],
            "lineStyle": {"width": 2, "color": "#94A3B8"},
            "itemStyle": {"color": "#94A3B8"},
        },
    ]
    return o


@ui.page("/model")
def model_page() -> None:
    with theme.page_shell("/model", "Model", "Forecast quality on the last 12 weeks, which the model never saw"):
        m = load_metrics()
        if not m:
            theme.empty_state("Metrics are not available. Run python -m scripts.train.", icon="query_stats")
            return
        h, one = m["horizon_12w"], m["one_step"]
        with ui.row().classes("w-full gap-3 no-wrap max-sm:flex-wrap"):
            for label, val, kw in (
                (
                    "MAE, 12 weeks ahead",
                    h["model"]["overall"]["mae"],
                    dict(
                        decimals=1,
                        suffix=" units",
                        sub=f"4-week average: {h['baseline_ma4']['overall']['mae']:.1f}",
                        tooltip="Average absolute error per product per week",
                    ),
                ),
                (
                    "WAPE, 12 weeks ahead",
                    h["model"]["overall"]["wape_pct"],
                    dict(
                        decimals=1,
                        suffix="%",
                        sub=f"4-week average: {h['baseline_ma4']['overall']['wape_pct']:.1f}%",
                        tooltip="Total absolute error divided by total units sold",
                    ),
                ),
                (
                    "MAE, next week",
                    one["model"]["overall"]["mae"],
                    dict(
                        decimals=1,
                        suffix=" units",
                        sub=f"4-week average: {one['baseline_ma4']['overall']['mae']:.1f}",
                        tooltip="Each week forecast from real history up to the week before",
                    ),
                ),
                (
                    "Range coverage",
                    h["coverage_p10_p90_pct"],
                    dict(
                        decimals=1,
                        suffix="%",
                        sub="of actual weeks inside the 10th to 90th band (target 80%)",
                        tooltip="Share of weeks where actual sales fell inside the forecast range",
                    ),
                ),
            ):
                with ui.element("div").style("flex:1 1 0; min-width:170px"):
                    theme.stat_card(label, val, **kw)
        with ui.card().classes("card w-full gap-2"):
            theme.section_title(
                "Model vs 4-week average, by ABC class",
                f"Test window: {m['test_weeks']} weeks from {m['cutoff_week']}. Lower is better.",
            )
            rows = []
            for cls, label in (
                ("overall", "All products"),
                ("class_A", "A products"),
                ("class_B", "B products"),
                ("class_C", "C products"),
            ):
                a, b = h["model"][cls], h["baseline_ma4"][cls]
                rows.append(
                    {
                        "group": label,
                        "mae_m": a["mae"],
                        "mae_b": b["mae"],
                        "wape_m": a["wape_pct"],
                        "wape_b": b["wape_pct"],
                        "gain": round(100 * (b["mae"] - a["mae"]) / b["mae"], 1),
                    }
                )
            cols = [
                {"headerName": "Group", "field": "group", "filter": False},
                {"headerName": "MAE model", "field": "mae_m", "numeric": True, "filter": False},
                {"headerName": "MAE 4-week avg", "field": "mae_b", "numeric": True, "filter": False},
                {"headerName": "WAPE model (%)", "field": "wape_m", "numeric": True, "filter": False},
                {"headerName": "WAPE 4-week avg (%)", "field": "wape_b", "numeric": True, "filter": False},
                {"headerName": "MAE improvement (%)", "field": "gain", "numeric": True, "filter": False},
            ]
            theme.aggrid(rows, cols, height="260px", page_size=10)
            ui.label(
                "12 weeks ahead means the model forecasts all 12 weeks at once from the cutoff, feeding its own forecasts back in. "
                "This is how a planner uses it, and it is harder than forecasting one week at a time."
            ).classes("t14 text2")
        with ui.row().classes("w-full gap-6 no-wrap max-md:flex-wrap"):
            with ui.card().classes("card gap-2").style("flex:1 1 400px; min-width:0"):
                wins = sum(
                    a < b
                    for a, b in zip(
                        m["mae_by_horizon_week"]["model"], m["mae_by_horizon_week"]["baseline_ma4"], strict=True
                    )
                )
                theme.section_title(
                    "Error by weeks ahead",
                    f"The model is ahead in {wins} of {m['test_weeks']} weeks; both get worse further out",
                )
                theme.themed_chart(lambda: _horizon(m), height="320px")
            with ui.card().classes("card gap-2").style("flex:1 1 400px; min-width:0"):
                theme.section_title(
                    "Choosing the loss function",
                    "Validation window of 12 weeks before the cutoff, never the test window",
                )
                rows = [
                    {"obj": k, "mae": v, "chosen": "chosen" if k == m["chosen_objective"] else ""}
                    for k, v in m["validation_mae_by_objective"].items()
                ]
                theme.aggrid(
                    rows,
                    [
                        {"headerName": "Training objective", "field": "obj", "minWidth": 200, "filter": False},
                        {"headerName": "Validation MAE", "field": "mae", "numeric": True, "filter": False},
                        {"headerName": "", "field": "chosen", "filter": False},
                    ],
                    height="190px",
                    page_size=10,
                )
                ui.label(
                    "The model optimises absolute error directly because demand is lumpy: a few large wholesale orders make squared error chase outliers."
                ).classes("t14 text2")
        with ui.card().classes("card w-full gap-1"):
            theme.section_title("Honest limits")
            for t in (
                "Weekly demand per product is lumpy (wholesale orders), so errors are large in relative terms: WAPE is about 60%.",
                "The improvement over the 4-week average is modest at the product-week level. It is smallest for A products and largest for C products.",
                "The 10th to 90th range covers fewer weeks than its label suggests; treat it as a guide, not a guarantee.",
                "Stock levels are simulated, so the reorder list shows how the rules behave, not a real warehouse.",
            ):
                ui.label(t).classes("t14")
