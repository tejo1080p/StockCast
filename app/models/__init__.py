"""SQLAlchemy models: products, weekly sales history and forecasts."""

from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    stock_code: Mapped[str] = mapped_column(String(20), primary_key=True)
    description: Mapped[str] = mapped_column(String(200))
    abc_class: Mapped[str] = mapped_column(String(1))
    revenue_gbp: Mapped[float] = mapped_column(Float)
    unit_price_gbp: Mapped[float] = mapped_column(Float)
    avg_weekly_12: Mapped[float] = mapped_column(Float)  # mean units per week, last 12 weeks
    std_weekly_26: Mapped[float] = mapped_column(Float)  # std of units per week, last 26 weeks
    stock_on_hand: Mapped[int] = mapped_column(Integer)  # simulated: the dataset has no stock levels


class WeeklySale(Base):
    __tablename__ = "weekly_sales"
    __table_args__ = (Index("ix_weekly_code_week", "stock_code", "week_start"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stock_code: Mapped[str] = mapped_column(ForeignKey("products.stock_code", ondelete="CASCADE"))
    week_start: Mapped[date] = mapped_column(Date)
    units: Mapped[int] = mapped_column(Integer)


class Forecast(Base):
    __tablename__ = "forecasts"
    __table_args__ = (Index("ix_forecast_code_kind", "stock_code", "kind", "week_start"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stock_code: Mapped[str] = mapped_column(ForeignKey("products.stock_code", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(8))  # backtest (test window, has actuals) / future
    week_start: Mapped[date] = mapped_column(Date)
    p10: Mapped[float] = mapped_column(Float)
    p50: Mapped[float] = mapped_column(Float)
    p90: Mapped[float] = mapped_column(Float)
    actual: Mapped[float | None] = mapped_column(Float, nullable=True)
    baseline: Mapped[float | None] = mapped_column(Float, nullable=True)
