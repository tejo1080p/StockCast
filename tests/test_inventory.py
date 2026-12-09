import math

import numpy as np
import pandas as pd
import pytest

from app.services import inventory


def _products(stock=100, std=10.0):
    return pd.DataFrame(
        {
            "stock_code": ["A"],
            "description": ["x"],
            "abc_class": ["A"],
            "std_weekly_26": [std],
            "stock_on_hand": [stock],
            "unit_price_gbp": [2.0],
        }
    )


def test_z_scores():
    assert math.isclose(inventory.z_for(0.95), 1.6449, abs_tol=1e-3)
    assert math.isclose(inventory.z_for(0.5), 0.0, abs_tol=1e-9)


def test_safety_stock_and_reorder_point_formulas():
    fc = np.full((1, 10), 50.0)
    t = inventory.reorder_table(_products(), fc, 0.95, 4, 1)
    z = inventory.z_for(0.95)
    assert math.isclose(t.loc[0, "safety_stock"], z * 10.0 * math.sqrt(4))
    assert math.isclose(t.loc[0, "reorder_point"], 50 * 4 + t.loc[0, "safety_stock"])


def test_order_quantity_covers_lead_plus_review_and_never_negative():
    fc = np.full((1, 10), 50.0)
    t = inventory.reorder_table(_products(stock=100), fc, 0.95, 2, 1)
    expected = math.ceil(50 * 3 + t.loc[0, "safety_stock"] - 100)
    assert t.loc[0, "order_qty"] == expected
    assert inventory.reorder_table(_products(stock=10_000), fc, 0.95, 2, 1).loc[0, "order_qty"] == 0


def test_status_bands():
    fc = np.full((1, 10), 50.0)
    rop = inventory.reorder_table(_products(), fc, 0.95, 2, 1).loc[0, "reorder_point"]
    assert inventory.reorder_table(_products(stock=int(rop) - 1), fc, 0.95, 2, 1).loc[0, "status"] == "reorder"
    assert inventory.reorder_table(_products(stock=int(rop * 1.2)), fc, 0.95, 2, 1).loc[0, "status"] == "watch"
    assert inventory.reorder_table(_products(stock=int(rop * 2)), fc, 0.95, 2, 1).loc[0, "status"] == "ok"


def test_higher_service_level_means_more_safety_stock():
    fc = np.full((1, 10), 50.0)
    lo = inventory.reorder_table(_products(), fc, 0.90, 2, 1).loc[0, "safety_stock"]
    hi = inventory.reorder_table(_products(), fc, 0.99, 2, 1).loc[0, "safety_stock"]
    assert hi > lo


def test_longer_lead_time_raises_reorder_point():
    fc = np.full((1, 10), 50.0)
    assert (
        inventory.reorder_table(_products(), fc, 0.95, 4, 1).loc[0, "reorder_point"]
        > inventory.reorder_table(_products(), fc, 0.95, 2, 1).loc[0, "reorder_point"]
    )


def test_zero_forecast_gives_infinite_cover():
    t = inventory.reorder_table(_products(), np.zeros((1, 10)), 0.95, 2, 1)
    assert np.isinf(t.loc[0, "days_of_cover"])


def test_abc_classes_follow_80_15_5_rule():
    rev = pd.Series([80, 10, 5, 3, 2], index=list("abcde"), dtype=float)
    cls = inventory.abc_classes(rev)
    assert cls["a"] == "A" and cls["b"] == "B" and cls["c"] == "B" and cls["e"] == "C"


@pytest.mark.parametrize("lead", [1, 8])
def test_lead_time_bounds_do_not_crash(lead):
    inventory.reorder_table(_products(), np.full((1, 10), 5.0), 0.95, lead, 2)
