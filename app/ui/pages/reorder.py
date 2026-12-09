"""Reorder list: every product with its stock, reorder point and suggested order. Sortable, filterable, exportable."""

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

        with ui.card().classes("card w-full gap-3"):
            planning.controls(grid.refresh)
            with ui.row().classes("w-full items-center justify-between"):
                ui.toggle(
                    FILTERS, value="reorder", on_change=lambda e: (state.update(status=e.value), grid.refresh())
                ).props("no-caps unelevated toggle-color=primary")
                ui.button("Export reorder list (CSV)", icon="download", on_click=export).props("outline no-caps")
        with ui.card().classes("card w-full"):
            grid()
        with ui.card().classes("card w-full gap-1"):
            theme.section_title(
                "How the numbers are worked out",
                "Lead time L and review period R in weeks; z comes from the service level",
            )
            for f in FORMULAS.values():
                ui.label(f).classes("t14 num")
