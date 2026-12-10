from app.services import catalog
from app.ui.pages.overview import lede_text


def test_lede_uses_the_real_numbers(client):
    o = catalog.overview(0.95, 2, 1)
    text = lede_text(o, catalog.load_metrics())
    assert f"{o['to_reorder']} of {o['products']} products" in text
    assert f"£{o['order_value_gbp']:,.0f}" in text
    assert "beat a 4-week average" in text


def test_total_demand_and_dateline(client):
    t = catalog.total_demand()
    assert len(t["history"]) >= 100 and len(t["future"]) == 10 and len(t["backtest"]) == 12
    we = catalog.week_ending()
    assert we and we < t["future"][0]["week"]
