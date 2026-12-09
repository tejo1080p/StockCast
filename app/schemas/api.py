"""Request and response shapes for the API."""

from typing import Literal

from pydantic import BaseModel, Field


class Planning(BaseModel):
    service_level: float = Field(
        0.95, ge=0.5, le=0.999, description="Target probability of not running out", examples=[0.95]
    )
    lead_time_weeks: int = Field(2, ge=1, le=8, description="Weeks between ordering and receiving stock")
    review_weeks: int = Field(1, ge=0, le=2, description="Weeks between orders")


class ReorderRow(BaseModel):
    stock_code: str
    description: str
    abc_class: Literal["A", "B", "C"]
    stock_on_hand: int
    reorder_point: float
    safety_stock: float
    order_qty: int
    days_of_cover: float | None
    status: Literal["reorder", "watch", "ok"]
    order_value_gbp: float


class StockUpdate(BaseModel):
    stock_on_hand: int = Field(ge=0, le=10_000_000, description="Units currently in the warehouse")
