"""Planning controls (service level, lead time, review period), remembered per browser."""

from collections.abc import Callable

from nicegui import app, ui

from app.core.config import get_settings
from app.services.inventory import SERVICE_LEVELS


def current() -> tuple[float, int, int]:
    s, u = get_settings(), app.storage.user
    return (
        float(u.get("service_level", s.default_service_level)),
        int(u.get("lead_time_weeks", s.default_lead_time_weeks)),
        int(u.get("review_weeks", s.default_review_weeks)),
    )


def controls(on_change: Callable[[], None]) -> None:
    sl, lead, review = current()

    def changed(key: str, value) -> None:
        app.storage.user[key] = value
        on_change()

    with ui.row().classes("w-full items-end gap-6 flex-wrap"):
        ui.select(
            SERVICE_LEVELS,
            value=sl if sl in SERVICE_LEVELS else 0.95,
            label="Service level",
            on_change=lambda e: changed("service_level", e.value),
        ).props("dense outlined").classes("w-40").tooltip(
            "Target chance of not running out of stock during the lead time"
        )
        with ui.column().classes("gap-0 w-56"):
            lbl = ui.label(f"Lead time: {lead} weeks").classes("t12 text2")
            ui.slider(
                min=1,
                max=8,
                step=1,
                value=lead,
                on_change=lambda e: (
                    setattr(lbl, "text", f"Lead time: {int(e.value)} weeks"),
                    changed("lead_time_weeks", int(e.value)),
                ),
            ).props('label aria-label="Lead time in weeks"')
        ui.select(
            {0: "0 weeks", 1: "1 week", 2: "2 weeks"},
            value=review if review in (0, 1, 2) else 1,
            label="Review period",
            on_change=lambda e: changed("review_weeks", e.value),
        ).props("dense outlined").classes("w-36").tooltip(
            "How often you place orders. A longer gap means each order must cover more weeks"
        )
