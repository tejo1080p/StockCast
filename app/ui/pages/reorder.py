"""Reorder list: every product with its stock, reorder point and suggested order. Sortable and exportable."""

from urllib.parse import urlencode

from nicegui import ui

from app.services.inventory import FORMULAS
from app.ui import planning, theme
from app.ui.pages import _table

FILTERS = {"reorder": "Reorder now", "watch": "Watch", "all": "All products"}


@ui.page("/reorder")
def reorder_page() -> None:
    with theme.page_shell("/reorder", "Reorder list", "What to order, how much, and why"):
        state = {"status": "reorder"}

        @ui.refreshable
        def grid() -> None:
            _table.table(status=None if state["status"] == "all" else state["status"], height="560px", page_size=20)

        def export() -> None:
            sl, lead, review = planning.current()
            ui.download(
                f"/api/v1/reorder.csv?{urlencode({'service_level': sl, 'lead_time_weeks': lead, 'review_weeks': review})}"
            )

        with ui.element("div").classes("desk"):
            ui.label("Planning").classes("smallcaps")
            planning.controls(grid.refresh)
        with ui.row().classes("w-full items-end justify-between gap-3").style("margin-top:10px"):
            theme.tabs(
                FILTERS,
                "reorder",
                lambda v: (state.update(status=v), grid.refresh()),
                label="Filter the reorder list",
            )
            theme.button("Export CSV", icon="download", on_click=export, kind="outline")
        grid()
        theme.notes(
            ["Lead time L and review period R are in weeks; z comes from the service level.", *FORMULAS.values()]
        )
