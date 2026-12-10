"""Database access for products, history and forecasts."""

from sqlalchemy import func, select, update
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


def total_history(s: Session) -> list[tuple]:
    q = (
        select(WeeklySale.week_start, func.sum(WeeklySale.units))
        .group_by(WeeklySale.week_start)
        .order_by(WeeklySale.week_start)
    )
    return [(r[0], float(r[1])) for r in s.execute(q)]


def total_forecasts(s: Session, kind: str) -> list[tuple]:
    q = (
        select(Forecast.week_start, func.sum(Forecast.p10), func.sum(Forecast.p50), func.sum(Forecast.p90))
        .where(Forecast.kind == kind)
        .group_by(Forecast.week_start)
        .order_by(Forecast.week_start)
    )
    return [(r[0], float(r[1]), float(r[2]), float(r[3])) for r in s.execute(q)]
