# StockCast — Demand Forecasting and Inventory Replenishment

An inventory planner needs to know what each product will sell in the coming weeks and when to reorder, so best-sellers do not run out and slow items do not pile up. StockCast forecasts weekly demand for 400 products with a range around each forecast, then turns it into a reorder point, safety stock and a suggested order quantity for the service level and lead time you choose.

**Live demo:** https://stockcast-fft3.onrender.com (free tier: the first load after idle takes about a minute) · **API docs:** `/docs`

![Overview](docs/screenshots/overview-desktop-light.png)
![Product forecast](docs/screenshots/product-desktop-light.png)

## Results

| Metric (last 12 weeks, 400 products, never seen in training) | Model | 4-week average |
|---|---|---|
| MAE, forecasting 12 weeks ahead (units per product per week) | **88.0** | 92.5 |
| WAPE, 12 weeks ahead | **59.6%** | 62.6% |
| MAE, next week | **78.2** | 84.9 |
| 10th to 90th percentile range holds the actual value | 68.6% of weeks (target 80%) | n/a |
| Tests | 25 passing | |

A modest but honest gain (5% over 12 weeks, 8% next week): weekly demand per product is lumpy. Details, by-class tables and caveats are in [RESULTS.md](RESULTS.md). Teaching guide: [GUIDE.md](GUIDE.md).

## Architecture

```mermaid
flowchart LR
  D[UCI Online Retail II] --> P[scripts.prepare_data: clean, weekly demand]
  P --> T[scripts.train: lag, rolling, season features; LightGBM p10 / p50 / p90]
  T --> L[scripts.load_db]
  L --> DB[(Neon Postgres: products, sales, forecasts)]
  DB --> S[Services: safety stock, reorder point, order quantity]
  S --> UI[NiceGUI: overview, reorder list, product, ABC, model]
  S --> API[FastAPI /api/v1, CSV export]
```

## Features
- **Overview:** forecast error vs baseline, products to reorder now, order value, revenue in A products, and the biggest reorder items.
- **Reorder list:** every product with stock, reorder point, suggested order, days of cover and status; filter, sort, export to CSV.
- **Planning controls:** service level, lead time and review period; everything recalculates (1 ms).
- **Product page:** past sales, a 12-week backtest and the next 10 weeks with a 10th to 90th percentile band; edit the stock and see the numbers change.
- **ABC analysis:** revenue concentration (A = first 80%, B = next 15%, C = last 5%).
- **Model:** backtest tables by class, error by weeks ahead, loss-function choice.

## Run locally
```bash
python -m venv .venv && .venv/Scripts/activate        # source .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt
cp .env.example .env                                    # DATABASE_URL (Neon or sqlite:///./local.db)
alembic upgrade head
python -m scripts.prepare_data                          # needs data/raw/online_retail_II.xlsx (UCI id 502)
python -m scripts.train && python -m scripts.load_db
python -m app                                           # http://localhost:8000
pytest -q
```

## Honest limitations
- The dataset records sales, not inventory. **Stock on hand is simulated** (seeded), so the reorder list shows how the rules behave, not a real warehouse.
- One retailer, two years, so the model saw one Christmas season. The gain over a 4-week average is modest.
- The forecast range is too narrow (69% coverage instead of 80%).
- Demand is forecast per product from sales, so stock-outs in the past appear as low demand.
- Safety stock uses the standard deviation of weekly demand, which is inflated by lumpy wholesale orders.
