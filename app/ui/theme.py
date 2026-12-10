"""StockCast design: editorial finance.

A weekly briefing from a financial newspaper. A serif masthead with a dateline and section links instead of a sidebar,
a generated lede, a row of figures, annotated charts and numbered footnotes. No cards and no shadows: columns, hairline
rules and whitespace. Claret marks the forecast and the things that need action.
"""

from __future__ import annotations

import html as _html
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from nicegui import app, context, ui

TOKENS = {
    "light": {
        "bg": "#FAF7F2",
        "text": "#1A1A1A",
        "text2": "#5E5A53",
        "rule": "#B9B2A6",
        "ink_rule": "#1A1A1A",
        "accent": "#8B1E3F",
        "accent_text": "#8B1E3F",
        "accent_soft": "#F0E1E4",
        "navy": "#1F3A5F",
        "paper": "#FFFFFF",
        "ok": "#3D6B4F",
    },
    "dark": {
        "bg": "#141210",
        "text": "#EDE6DA",
        "text2": "#A89F91",
        "rule": "#4A443C",
        "ink_rule": "#EDE6DA",
        "accent": "#D45A7A",
        "accent_text": "#E27C97",
        "accent_soft": "#34202A",
        "navy": "#8FB0D9",
        "paper": "#1C1916",
        "ok": "#8FC3A0",
    },
}
FONT_URL = (
    "https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400"
    "&family=Source+Sans+3:wght@400;500;600;700&display=swap"
)
SERIF = "'Source Serif 4', Georgia, 'Times New Roman', serif"
SANS = "'Source Sans 3', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"


@dataclass
class NavItem:
    path: str
    label: str
    icon: str = ""


@dataclass
class ProductConfig:
    name: str
    tagline: str
    nav: list[NavItem]
    github_url: str
    guide_url: str
    about_problem: str
    about_mermaid: str
    about_stack: list[str]
    week_ending: Callable[[], str | None] = lambda: None  # ISO date of the last observed week
    about_results: list[tuple[str, str]] = field(default_factory=list)  # (label, value)


_CFG: ProductConfig | None = None


def configure(cfg: ProductConfig) -> None:
    global _CFG
    _CFG = cfg


def cfg() -> ProductConfig:
    assert _CFG is not None, "call theme.configure() at startup"
    return _CFG


CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="__FONT_URL__" rel="stylesheet">
<style>
:root { __LIGHT__ --serif:__SERIF__; --sans:__SANS__; }
body.body--dark { __DARK__ }
html, body { background:var(--bg) !important; color:var(--text); font-family:var(--sans); font-size:17px; -webkit-font-smoothing:antialiased; }
.q-page, .q-layout, .nicegui-content { background:var(--bg); }
.nicegui-content { max-width:1120px; margin:0 auto; width:100%; padding:0 28px 64px; gap:0; align-items:stretch; animation:fade 180ms ease-out both; }
@media (max-width:759px) { .nicegui-content { padding:0 16px 48px; } }
@keyframes fade { from { opacity:0; } to { opacity:1; } }
.serif { font-family:var(--serif); }
.num { font-variant-numeric:tabular-nums lining-nums; }
.text2 { color:var(--text2); } .text1 { color:var(--text); } .accent-text { color:var(--accent-text); }
.t12 { font-size:12px; } .t13 { font-size:13px; } .t14 { font-size:14px; } .t15 { font-size:15px; } .t16 { font-size:16px; } .t18 { font-size:18px; }
.w500 { font-weight:500; } .w600 { font-weight:600; } .w700 { font-weight:700; }
.smallcaps { font-size:12px; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:var(--text2); }

/* masthead */
.mast { width:100%; padding-top:18px; }
.mast-top { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; font-size:13px; color:var(--text2); padding-bottom:10px; }
.mast-top .dateline { letter-spacing:0.08em; text-transform:uppercase; font-weight:600; font-size:12px; }
.mast-tools { display:flex; gap:18px; align-items:center; }
.linkbtn { background:none; border:0; padding:6px 0; margin:0; font:inherit; font-size:13px; font-weight:600; color:var(--text); cursor:pointer; text-decoration:underline; text-underline-offset:3px; text-decoration-color:var(--rule); min-height:32px; }
.linkbtn:hover { color:var(--accent-text); text-decoration-color:var(--accent-text); }
.mast-title { text-align:center; padding:14px 0 12px; border-top:1px solid var(--rule); }
.mast-title a { font-family:var(--serif); font-weight:600; font-size:68px; line-height:1; letter-spacing:-0.025em; color:var(--text); text-decoration:none; }
.mast-title .tag { font-family:var(--serif); font-style:italic; color:var(--text2); font-size:17px; margin-top:6px; }
@media (max-width:759px) { .mast-title a { font-size:44px; } .mast-title .tag { font-size:15px; } }
.mast-rule { border-top:2px solid var(--ink-rule); }
.sections { display:flex; justify-content:center; flex-wrap:wrap; border-bottom:1px solid var(--rule); }
.sections a { padding:11px 20px; font-size:13px; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; color:var(--text); text-decoration:none; position:relative; min-height:44px; display:inline-flex; align-items:center; }
.sections a + a { border-left:1px solid var(--rule); }
.sections a:hover { color:var(--accent-text); }
.sections a.on { color:var(--accent-text); }
.sections a.on::after { content:''; position:absolute; left:20px; right:20px; bottom:-1px; height:3px; background:var(--accent); }
@media (max-width:759px) { .sections { flex-wrap:nowrap; overflow-x:auto; justify-content:flex-start; scrollbar-width:none; } .sections::-webkit-scrollbar { display:none; } .sections a { padding:10px 14px; white-space:nowrap; } .sections a.on::after { left:14px; right:14px; } }

/* page head, lede, figures, sections */
.headline { padding:28px 0 6px; }
.headline h1 { font-family:var(--serif); font-weight:600; font-size:40px; line-height:1.1; letter-spacing:-0.015em; margin:0; }
.headline .deck { font-size:18px; color:var(--text2); margin-top:8px; max-width:720px; line-height:1.45; }
@media (max-width:759px) { .headline h1 { font-size:30px; } .headline .deck { font-size:16px; } }
.lede { font-family:var(--serif); font-size:26px; line-height:1.4; font-weight:400; margin:18px 0 6px; max-width:900px; }
.lede b { font-weight:600; color:var(--accent-text); }
@media (max-width:759px) { .lede { font-size:21px; } }
.figures { display:grid; grid-template-columns:repeat(var(--n, 3), minmax(0,1fr)); border-top:2px solid var(--ink-rule); border-bottom:1px solid var(--rule); margin:22px 0 4px; }
.figure { padding:16px 22px 14px; min-width:0; }
.figure:first-child { padding-left:0; }
.figure + .figure { border-left:1px solid var(--rule); }
.figure .lab { font-size:12px; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; color:var(--text2); display:flex; gap:6px; align-items:center; }
.figure .val { font-family:var(--serif); font-size:46px; font-weight:600; line-height:1.1; letter-spacing:-0.02em; font-variant-numeric:tabular-nums lining-nums; margin-top:4px; }
.figure .val small { font-size:20px; font-weight:400; color:var(--text2); margin-left:4px; letter-spacing:0; }
.figure .cap { font-size:14px; color:var(--text2); margin-top:2px; line-height:1.35; }
.figure.alert .val { color:var(--accent-text); }
@media (max-width:759px) { .figures { grid-template-columns:repeat(2, minmax(0,1fr)); } .figure { padding:12px 12px 10px; } .figure:nth-child(odd) { padding-left:0; } .figure:nth-child(odd) { border-left:0; } .figure:nth-child(n+3) { border-top:1px solid var(--rule); } .figure .val { font-size:34px; } }
.sec { margin-top:30px; }
.sec-head { border-top:1px solid var(--rule); padding-top:14px; display:flex; justify-content:space-between; align-items:baseline; gap:14px; flex-wrap:wrap; }
.sec-head h2 { font-family:var(--serif); font-weight:600; font-size:24px; margin:0; letter-spacing:-0.01em; }
.sec-head .sub { font-size:15px; color:var(--text2); margin-top:2px; }
.source { font-size:12px; color:var(--text2); font-style:italic; margin-top:6px; }
.notes { margin-top:44px; border-top:2px solid var(--ink-rule); padding-top:12px; }
.notes ol { margin:8px 0 0; padding-left:22px; font-size:14px; color:var(--text2); line-height:1.5; }
.notes li { margin-bottom:6px; padding-left:4px; }
.cols2 { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:0 40px; width:100%; }
.cols2 > div + div { border-left:1px solid var(--rule); padding-left:40px; }
@media (max-width:899px) { .cols2 { grid-template-columns:minmax(0,1fr); } .cols2 > div + div { border-left:0; padding-left:0; } }
.prose { font-size:17px; line-height:1.6; max-width:760px; }
.dropcap::first-letter { font-family:var(--serif); font-size:3.1em; float:left; line-height:0.9; padding:6px 8px 0 0; color:var(--accent-text); font-weight:600; }

/* tabs, status, tables */
.tabs { display:flex; gap:22px; border-bottom:1px solid var(--rule); flex-wrap:wrap; }
.tabs button { background:none; border:0; padding:8px 0 9px; font:inherit; font-size:15px; font-weight:600; color:var(--text2); cursor:pointer; border-bottom:3px solid transparent; margin-bottom:-1px; min-height:40px; }
.tabs button:hover { color:var(--text); }
.tabs button.on { color:var(--accent-text); border-bottom-color:var(--accent); }
.st { font-weight:700; font-size:12px; letter-spacing:0.08em; text-transform:uppercase; white-space:nowrap; }
.st-reorder { color:var(--accent-text); } .st-watch { color:var(--text); font-style:italic; } .st-ok { color:var(--text2); }
.st-reorder::before { content:'\\25CF\\00a0'; } .st-watch::before { content:'\\25D0\\00a0'; } .st-ok::before { content:'\\25CB\\00a0'; }
.rank { display:grid; grid-template-columns:34px 1fr auto; gap:12px; padding:9px 0; border-bottom:1px solid var(--rule); align-items:baseline; width:100%; }
.rank a { color:var(--text); text-decoration:none; font-weight:600; } .rank a:hover { color:var(--accent-text); text-decoration:underline; }
.rank .n { font-family:var(--serif); font-size:20px; color:var(--text2); font-variant-numeric:tabular-nums; }

/* controls */
.q-btn { border-radius:2px; text-transform:none; font-weight:600; letter-spacing:0.02em; min-height:42px; padding:0 20px; font-size:15px; }
.q-btn.btn-primary { background:var(--text) !important; color:var(--bg) !important; }
.q-btn.btn-primary:hover { background:var(--accent) !important; color:#fff !important; }
.q-btn.btn-outline { background:transparent !important; color:var(--text) !important; border:1px solid var(--text); }
.q-btn.btn-outline:hover { border-color:var(--accent); color:var(--accent-text) !important; }
.q-btn.btn-ghost { color:var(--text) !important; } .q-btn.btn-ghost:hover { background:color-mix(in srgb, var(--text) 8%, transparent) !important; }
.q-btn.is-disabled, .q-btn[disabled] { opacity:.45 !important; }
.icon-btn { width:42px; height:42px; padding:0 !important; }
.q-field--outlined .q-field__control { border-radius:2px; background:var(--paper); }
.q-field--outlined .q-field__control:before { border-color:var(--rule); }
.q-field--outlined:hover .q-field__control:before { border-color:var(--text); }
.q-field--outlined.q-field--focused .q-field__control:after { border-color:var(--accent); border-width:2px; }
.q-field__control, .q-field__native, .q-field__label, .q-field__marginal, .q-select__dropdown-icon { color:var(--text) !important; }
.q-field__label { color:var(--text2) !important; }
.q-field__bottom { color:var(--accent-text) !important; }
:focus-visible { outline:3px solid var(--accent) !important; outline-offset:2px; }
.q-menu, .q-dialog__inner > .q-card { background:var(--bg); color:var(--text); border:1px solid var(--text); border-radius:2px; box-shadow:none; }
.q-tooltip { background:var(--text); color:var(--bg); border-radius:2px; font-size:13px; max-width:320px; }
.q-notification { border-radius:2px; }
.q-slider__track { background:var(--rule) !important; opacity:1 !important; }
.q-slider__selection { background:var(--text) !important; }
.q-slider__thumb { color:var(--accent) !important; }
.q-slider__text, .q-slider__pin { color:#fff !important; }
.q-item { color:var(--text); }
.desk { display:flex; gap:28px; align-items:flex-end; flex-wrap:wrap; padding:14px 0 6px; width:100%; }
.shimmer { background:linear-gradient(90deg, var(--rule) 25%, var(--bg) 37%, var(--rule) 63%); background-size:400% 100%; animation:shimmer 1.4s ease-in-out infinite; }
@keyframes shimmer { 0% { background-position:100% 50%; } 100% { background-position:0 50%; } }

/* aggrid: hairline rows, no zebra, small caps headers */
.ag-theme-quartz, .ag-theme-quartz-dark { --ag-font-family:__SANS__; --ag-font-size:15px; --ag-background-color:var(--bg); --ag-foreground-color:var(--text);
  --ag-header-background-color:var(--bg); --ag-header-foreground-color:var(--text2); --ag-border-color:var(--rule); --ag-row-border-color:var(--rule);
  --ag-odd-row-background-color:var(--bg); --ag-row-hover-color:var(--accent-soft); --ag-wrapper-border-radius:0; --ag-secondary-foreground-color:var(--text2);
  --ag-input-focus-border-color:var(--accent); --ag-header-height:40px; --ag-row-height:42px; }
.ag-root-wrapper { background:var(--bg) !important; border:0 !important; color:var(--text); border-radius:0 !important; }
.ag-header, .ag-paging-panel, .ag-row, .ag-cell { background:var(--bg); color:var(--text); border-color:var(--rule) !important; }
.ag-header { border-bottom:1px solid var(--ink-rule) !important; }
.ag-header-row, .ag-header-viewport, .ag-header-container, .ag-header-cell { background:var(--bg) !important; }
.ag-header-cell-text { color:var(--text2); font-weight:700; font-size:11px; letter-spacing:0.05em; text-transform:uppercase; }
.ag-row-hover .ag-cell { background:var(--accent-soft); }
.ag-right-aligned-cell, .ag-cell.num { font-variant-numeric:tabular-nums lining-nums; }
.ag-cell { cursor:default; } .clickable-rows .ag-cell { cursor:pointer; }
.ag-header-cell-filter-button { display:none; }
.ag-theme-quartz, .ag-theme-quartz-dark { --ag-cell-horizontal-border:none; --ag-header-column-separator-display:none; --ag-header-column-resize-handle-display:none; }
.notes ol { list-style:decimal; }
.ag-cell, .ag-header-cell, .ag-header-group-cell { border-left:0 !important; border-right:0 !important; }
.ag-cell { border-top:0 !important; border-bottom:1px solid var(--rule) !important; }
.ag-cell-wrapper { overflow:visible; }
.ag-paging-panel { font-size:13px; color:var(--text2); }
.nicegui-markdown { color:var(--text); }
@media print { .mast-tools, .sections, .no-print { display:none !important; } }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration:0.01ms !important; animation-iteration-count:1 !important; transition-duration:0.01ms !important; }
}
</style>
"""


def _css() -> str:
    def block(mode: str) -> str:
        pairs = {k.replace("_", "-"): v for k, v in TOKENS[mode].items()}
        return " ".join(f"--{k}:{v};" for k, v in pairs.items())

    return (
        CSS.replace("__FONT_URL__", FONT_URL)
        .replace("__SERIF__", SERIF)
        .replace("__SANS__", SANS)
        .replace("__LIGHT__", block("light"))
        .replace("__DARK__", block("dark"))
    )


def is_dark() -> bool:
    try:
        return bool(app.storage.user.get("dark", False))
    except RuntimeError:
        return False


# ---------- themed charts: rebuilt when the edition toggles
def _charts() -> list[tuple[Any, Callable[[], dict]]]:
    return context.client.__dict__.setdefault("_themed_charts", [])


def chart_colors() -> dict[str, str]:
    return dict(TOKENS["dark" if is_dark() else "light"])


def base_chart(x_name: str = "", y_name: str = "") -> dict:
    c = chart_colors()
    axis = {
        "axisLine": {"lineStyle": {"color": c["ink_rule"]}},
        "axisTick": {"show": False},
        "axisLabel": {"color": c["text2"], "fontSize": 13, "fontFamily": SANS},
        "nameTextStyle": {"color": c["text2"], "fontFamily": SANS},
    }
    return {
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": SANS, "color": c["text"]},
        "color": [c["text"], c["accent"], c["navy"]],
        "animationDuration": 500,
        "title": {
            "text": y_name,
            "left": 0,
            "top": 0,
            "textStyle": {"color": c["text2"], "fontFamily": SANS, "fontSize": 13, "fontWeight": 400},
        },
        "grid": {"left": 8, "right": 64, "top": 40, "bottom": 36, "containLabel": True},
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": c["paper"],
            "borderColor": c["rule"],
            "borderWidth": 1,
            "textStyle": {"color": c["text"], "fontSize": 13},
            "extraCssText": "border-radius:2px; box-shadow:none;",
        },
        "xAxis": {
            "type": "category",
            "name": x_name,
            "nameLocation": "middle",
            "nameGap": 28,
            **axis,
            "splitLine": {"show": False},
        },
        "yAxis": {
            "type": "value",
            **axis,
            "axisLine": {"show": False},
            "splitLine": {"lineStyle": {"color": c["rule"], "type": "dotted"}},
        },
    }


def themed_chart(build: Callable[[], dict], height: str = "320px") -> Any:
    chart = ui.echart(build()).classes("w-full").style(f"height: {height}")
    _charts().append((chart, build))
    return chart


def _apply_dark(dark: bool) -> None:
    app.storage.user["dark"] = dark
    context.client.__dict__["_dark_mode"].set_value(dark)
    for chart, build in list(_charts()):
        try:
            chart.options.clear()
            chart.options.update(build())
            chart.update()
        except Exception:
            pass


# ---------- components
def button(label: str = "", *args: Any, kind: str = "primary", **kwargs: Any) -> ui.button:
    """Squared buttons without Quasar brand colours; `kind` is primary (ink), outline or ghost."""
    kwargs.setdefault("color", None)
    return ui.button(label, *args, **kwargs).props("unelevated no-caps").classes(f"btn-{kind}")


def status_html(text: str, kind: str = "ok") -> str:
    """A status word in small caps with a marker; kind is reorder, watch or ok."""
    return f'<span class="st st-{kind}">{_html.escape(str(text))}</span>'


def marker_html(text: str, kind: str = "neutral") -> str:
    k = {"danger": "reorder", "warning": "watch", "success": "ok"}.get(kind, "ok")
    return status_html(text, k)


def pill(text: str, kind: str = "neutral") -> ui.html:
    return ui.html(marker_html(text, kind), sanitize=False)


pill_html = marker_html


def figures(items: list[dict]) -> None:
    """A row of large serif figures. Each item: label, value (str), caption, tooltip, alert (bool)."""
    with ui.element("div").classes("figures").style(f"--n:{len(items)}"):
        for it in items:
            with ui.element("div").classes("figure" + (" alert" if it.get("alert") else "")):
                with ui.element("div").classes("lab"):
                    ui.label(it["label"])
                    if it.get("tooltip"):
                        ui.icon("info", size="15px").tooltip(it["tooltip"]).props(f'aria-label="{it["tooltip"]}"')
                ui.html(
                    f'<span class="val">{_html.escape(str(it["value"]))}'
                    + (f"<small>{_html.escape(it['unit'])}</small>" if it.get("unit") else "")
                    + "</span>",
                    sanitize=False,
                )
                if it.get("caption"):
                    ui.label(it["caption"]).classes("cap")


def section(title: str, subtitle: str = "") -> ui.element:
    """A titled section opened by a hairline rule; returns the container to add content to."""
    box = ui.element("div").classes("sec w-full")
    with box:
        with ui.element("div").classes("sec-head"):
            with ui.column().classes("gap-0"):
                ui.html(f"<h2>{_html.escape(title)}</h2>", sanitize=False)
                if subtitle:
                    ui.label(subtitle).classes("sub")
    return box


def section_title(title: str, subtitle: str = "") -> None:
    with ui.column().classes("gap-0"):
        ui.html(
            f'<h2 class="serif" style="font-size:22px;margin:0;font-weight:600">{_html.escape(title)}</h2>',
            sanitize=False,
        )
        if subtitle:
            ui.label(subtitle).classes("t15 text2")


def source(text: str) -> None:
    ui.label(text).classes("source")


def notes(items: list[str]) -> None:
    """Numbered method notes at the foot of the page."""
    with ui.element("div").classes("notes"):
        ui.label("Notes").classes("smallcaps")
        ui.html(
            "<ol>" + "".join(f"<li>{_html.escape(t)}</li>" for t in items) + "</ol>",
            sanitize=False,
        )


def tabs(options: dict[str, str], value: str, on_change: Callable[[str], None], label: str = "") -> ui.element:
    """Text tabs with a claret underline on the active one."""
    btns: dict[str, ui.element] = {}
    box = ui.element("div").classes("tabs").props(f'role="group" aria-label="{_html.escape(label)}"')

    def pick(key: str) -> None:
        for k, b in btns.items():
            b.classes(add="on") if k == key else b.classes(remove="on")
            b.props(f'aria-pressed="{"true" if k == key else "false"}"')
        on_change(key)

    with box:
        for key, text in options.items():
            b = ui.element("button").props(f'type="button" aria-pressed="{"true" if key == value else "false"}"')
            if key == value:
                b.classes("on")
            with b:
                ui.label(text)
            b.on("click", lambda _=None, k=key: pick(k))
            btns[key] = b
    return box


def skeleton(height: int = 120, rows: int = 1) -> ui.column:
    with ui.column().classes("w-full gap-2") as col:
        for _ in range(rows):
            ui.element("div").classes("shimmer w-full").style(f"height: {height}px")
    return col


def empty_state(
    message: str, action_label: str | None = None, on_action: Callable | None = None, icon: str = "inbox"
) -> ui.column:
    with ui.column().classes("w-full items-center gap-3 py-10 text-center") as col:
        ui.icon(icon, size="36px").classes("text2")
        ui.label(message).classes("t16 text2 serif").style("max-width:460px; font-style:italic")
        if action_label and on_action:
            button(action_label, on_click=on_action, kind="outline")
    return col


def error_state(message: str, on_retry: Callable | None = None) -> ui.column:
    with ui.column().classes("w-full items-center gap-3 py-10 text-center") as col:
        ui.icon("cloud_off", size="36px").classes("text2")
        ui.label(message).classes("t16 text2 serif").style("max-width:460px; font-style:italic")
        if on_retry:
            button("Try again", on_click=on_retry, kind="outline")
    return col


def aggrid(
    rows: list[dict],
    columns: list[dict],
    *,
    height: str = "420px",
    html_cols: list[int] | None = None,
    on_row_click: Callable | None = None,
    page_size: int = 20,
) -> Any:
    for c in columns:
        c.setdefault("sortable", True)
        c.setdefault("filter", False)
        c.setdefault("resizable", True)
        if c.pop("numeric", False):
            c["headerClass"] = "ag-right-aligned-header"
            c["cellClass"] = ["ag-right-aligned-cell", "num"]
    paged = len(rows) > page_size
    options: dict[str, Any] = {
        "columnDefs": columns,
        "rowData": rows,
        "animateRows": False,
        "defaultColDef": {"minWidth": 90, "flex": 1},
    }
    if paged:
        options |= {
            "pagination": True,
            "paginationPageSize": page_size,
            "paginationPageSizeSelector": [10, 20, 50, 100],
        }
    grid = ui.aggrid(options, html_columns=html_cols or [], theme="quartz").classes(
        "w-full" + (" clickable-rows" if on_row_click else "")
    )
    shown = min(len(rows), page_size)
    grid.style(f"height: {shown * 42 + (104 if paged else 46)}px")
    if on_row_click:
        grid.on("cellClicked", lambda e: on_row_click(e.args.get("data", {})))
    return grid


# ---------- app shell
def _about_dialog() -> ui.dialog:
    c = cfg()
    with ui.dialog() as dialog, ui.card().classes("p-6 gap-4").style("width: min(780px, 96vw); max-width: 96vw"):
        with ui.row().classes("w-full items-center justify-between no-wrap"):
            ui.html(
                f'<h2 class="serif" style="font-size:28px;margin:0;font-weight:600">About {c.name}</h2>', sanitize=False
            )
            button(icon="close", on_click=dialog.close, kind="ghost").props("round aria-label=Close").classes(
                "icon-btn"
            )
        ui.label(c.about_problem).classes("prose")
        ui.label("Architecture").classes("smallcaps")
        ui.mermaid(c.about_mermaid).classes("w-full")
        ui.label("Tech stack").classes("smallcaps")
        ui.label(" · ".join(c.about_stack)).classes("t15")
        if c.about_results:
            ui.label("Measured results").classes("smallcaps")
            with ui.element("div").classes("figures").style(f"--n:{len(c.about_results)}; margin:0"):
                for label, value in c.about_results:
                    with ui.element("div").classes("figure"):
                        ui.label(label).classes("lab")
                        ui.html(
                            f'<span class="val" style="font-size:30px">{_html.escape(value)}</span>', sanitize=False
                        )
        with ui.row().classes("gap-3"):
            button(
                "View on GitHub",
                icon="code",
                on_click=lambda: ui.navigate.to(c.github_url, new_tab=True),
                kind="outline",
            )
            button(
                "Read the guide",
                icon="menu_book",
                on_click=lambda: ui.navigate.to(c.guide_url, new_tab=True),
                kind="ghost",
            )
    return dialog


def _dateline() -> str:
    we = cfg().week_ending()
    if not we:
        return "Weekly briefing"
    d = date.fromisoformat(we)
    return f"Weekly briefing · week ending {d.day} {d.strftime('%b %Y')}"


@contextmanager
def page_shell(active: str, title: str, description: str) -> Iterator[None]:
    c = cfg()
    ui.add_head_html(_css())
    ui.colors(primary="var(--accent)", positive="var(--ok)", negative="var(--accent)", warning="var(--text)")
    dark = is_dark()
    context.client.__dict__["_dark_mode"] = ui.dark_mode(dark)
    ui.page_title(f"{title} · {c.name}")
    about = _about_dialog()

    with ui.element("header").classes("mast"):
        with ui.element("div").classes("mast-top"):
            ui.label(_dateline()).classes("dateline")
            with ui.element("div").classes("mast-tools no-print"):
                edition = (
                    ui.element("button")
                    .classes("linkbtn")
                    .props('type="button" aria-label="Switch between light and dark theme"')
                )
                with edition:
                    label = ui.label("Day edition" if dark else "Night edition")

                def flip() -> None:
                    new = not is_dark()
                    _apply_dark(new)
                    label.text = "Day edition" if new else "Night edition"

                edition.on("click", flip)
                about_btn = (
                    ui.element("button").classes("linkbtn").props('type="button" aria-label="About this project"')
                )
                with about_btn:
                    ui.label("About")
                about_btn.on("click", about.open)
                gh = (
                    ui.link("GitHub", c.github_url, new_tab=True)
                    .classes("linkbtn")
                    .props('aria-label="Open GitHub repository"')
                )
                gh.style("text-decoration:underline")
        with ui.element("div").classes("mast-title"):
            ui.link(c.name, "/").props('aria-label="StockCast home"')
            ui.label(c.tagline).classes("tag")
        ui.element("div").classes("mast-rule")
        with ui.element("nav").classes("sections").props('aria-label="Sections"'):
            for item in c.nav:
                a = ui.link(item.label, item.path).classes("on" if item.path == active else "")
                if item.path == active:
                    a.props('aria-current="page"')

    with ui.element("div").classes("headline"):
        ui.html(f"<h1>{_html.escape(title)}</h1>", sanitize=False)
        ui.label(description).classes("deck")
    yield
