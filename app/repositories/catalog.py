"""Database access for products, history and forecasts."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Forecast, Product, WeeklySale


def all_products(s: Session) -> list[Product]:
    return list(s.scalars(select(Product).order_by(Product.revenue_gbp.desc())))


def get_product(s: Session, code: str) -> Product | None:
    return s.get(Product, code)


def history(s: Session, code: str) -> list[tuple]:
    q = (
        select(WeeklySale.week_start, WeeklySale.units)
        .where(WeeklySale.stock_code == code)
        .order_by(WeeklySale.week_start)
    )
    return [(r[0], r[1]) for r in s.execute(q)]


def forecasts(s: Session, code: str, kind: str) -> list[Forecast]:
    q = select(Forecast).where(Forecast.stock_code == code, Forecast.kind == kind).order_by(Forecast.week_start)
    return list(s.scalars(q))


def future_matrix(s: Session) -> list[tuple]:
    q = select(Forecast.stock_code, Forecast.week_start, Forecast.p50, Forecast.p10, Forecast.p90).where(
        Forecast.kind == "future"
    )
    return [tuple(r) for r in s.execute(q)]


def set_stock(s: Session, code: str, stock: int) -> bool:
    res = s.execute(update(Product).where(Product.stock_code == code).values(stock_on_hand=stock))
    return res.rowcount > 0
