"""Chart builders shared by the overview and the product page."""

from datetime import date

from app.ui import theme


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def demand_chart(
    history: list[tuple],
    backtest: list[dict],
    future: list[dict],
    *,
    unit_name: str,
    divisor: float = 1.0,
    weeks_shown: int = 52,
    show_band: bool = True,
) -> dict:
    """Actuals as an ink line, the forecast as a dashed claret line with a pale range band, a "Forecast →" rule at the
    first forecast week, direct end labels instead of a legend, and one note on the highest actual week."""
    c = theme.chart_colors()
    hist = history[-weeks_shown:]
    hist_weeks = [w for w, _ in hist]
    fut_weeks = [f["week"] for f in future]
    weeks = hist_weeks + fut_weeks
    bt_by = {b["week"]: b for b in backtest}

    def k(v: float | None) -> float | None:
        return None if v is None else round(v / divisor, 2)

    actual = [k(u) for _, u in hist] + [None] * len(fut_weeks)
    p50 = [k(bt_by[w]["p50"]) if w in bt_by else None for w in hist_weeks] + [k(f["p50"]) for f in future]
    p10 = [k(bt_by[w]["p10"]) if w in bt_by else None for w in hist_weeks] + [k(f["p10"]) for f in future]
    p90 = [k(bt_by[w]["p90"]) if w in bt_by else None for w in hist_weeks] + [k(f["p90"]) for f in future]
    band = [None if a is None else round(b - a, 2) for a, b in zip(p10, p90, strict=True)]

    o = theme.base_chart("", unit_name)
    o["xAxis"]["data"] = weeks
    o["xAxis"]["axisLabel"] = {**o["xAxis"]["axisLabel"], "hideOverlap": True}
    o["legend"] = {"show": False}
    series: list[dict] = [
        {
            "name": "10th",
            "type": "line",
            "data": p10,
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
            "silent": True,
            "areaStyle": {"color": c["accent"], "opacity": 0.14},
        },
    ]
    if not show_band:
        series = []
    recent = range(max(len(hist) - 26, 0), len(hist))
    peak_i = max(recent, key=lambda i: hist[i][1]) if hist else None
    actual_series: dict = {
        "name": "Actual",
        "type": "line",
        "data": actual,
        "showSymbol": False,
        "lineStyle": {"width": 2, "color": c["text"]},
        "itemStyle": {"color": c["text"]},
        "endLabel": {
            "show": True,
            "formatter": "Actual",
            "color": c["text"],
            "fontFamily": theme.SERIF,
            "fontStyle": "italic",
            "fontSize": 14,
        },
    }
    if peak_i is not None:
        actual_series["markPoint"] = {
            "symbol": "circle",
            "symbolSize": 8,
            "itemStyle": {"color": c["text"]},
            "label": {
                "show": True,
                "position": "right",
                "color": c["text"],
                "fontSize": 12,
                "fontFamily": theme.SANS,
                "formatter": f"Highest week: {actual[peak_i]:,.0f} ({short_date(hist_weeks[peak_i])})",
            },
            "data": [{"coord": [hist_weeks[peak_i], actual[peak_i]]}],
        }
    series.append(actual_series)
    forecast_series: dict = {
        "name": "Forecast",
        "type": "line",
        "data": p50,
        "showSymbol": False,
        "lineStyle": {"width": 2.2, "color": c["accent"], "type": "dashed"},
        "itemStyle": {"color": c["accent"]},
        "endLabel": {
            "show": True,
            "formatter": "Forecast",
            "color": c["accent"],
            "fontFamily": theme.SERIF,
            "fontStyle": "italic",
            "fontSize": 14,
        },
    }
    if fut_weeks:
        forecast_series["markLine"] = {
            "silent": True,
            "symbol": "none",
            "lineStyle": {"color": c["text"], "type": "solid", "width": 1},
            "label": {
                "formatter": "Forecast →",
                "position": "end",
                "color": c["accent"],
                "fontFamily": theme.SERIF,
                "fontStyle": "italic",
                "fontSize": 14,
            },
            "data": [{"xAxis": fut_weeks[0]}],
        }
    series.append(forecast_series)
    o["series"] = series
    return o
