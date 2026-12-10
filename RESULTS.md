# StockCast — Results

All numbers come from scripts in this repo. Raw outputs: `eval/outputs/metrics.json` (training and backtest), `data_summary.json` (cleaning) and `latency.json`.

## Data (`python -m scripts.prepare_data`)

UCI Online Retail II: 1,067,371 invoice lines from a UK online retailer. Cleaning: 19,494 lines on cancelled invoices removed, 6,207 with non-positive quantity or price, 4,793 non-product codes (postage, fees, samples), 30 single lines above 5,000 units (one-off bulk buys that would swamp the error metric). Result: 1,036,847 usable lines, 4,675 products. The first and last calendar weeks are partial and dropped, leaving **104 weeks** (7 Dec 2009 to 28 Nov 2011). The **400 top products by revenue** that were still selling in the last 8 weeks and have at least 60 weeks of history are kept: 55.0% of all revenue, 38,511 product-weeks, 8.3% of them with zero sales.

## Forecast accuracy (`python -m scripts.train`)

Time-based split. Training uses weeks up to 11 Sep 2011 (92 weeks). The **test window is the last 12 weeks** (12 Sep to 28 Nov 2011), which includes the build-up to Christmas. Metrics are per product per week over 400 products (4,800 product-weeks; products must be at least 4 weeks old at the cutoff). Baseline: the average of the last 4 weeks before the cutoff, held flat.

**12 weeks ahead (how a planner uses it: the model forecasts all 12 weeks from the cutoff, feeding its own forecasts back in)**

| Group | MAE model | MAE baseline | MAE improvement | WAPE model | WAPE baseline |
|---|---|---|---|---|---|
| All products | **88.0** | 92.5 | 4.9% | **59.6%** | 62.6% |
| A products (80% of revenue) | 105.3 | 109.0 | 3.4% | 56.6% | 58.6% |
| B products | 62.3 | 66.6 | 6.4% | 70.7% | 75.5% |
| C products | 66.6 | 75.1 | 11.3% | 62.8% | 70.9% |

**Next week only (each week forecast from real history up to the week before)**

| Group | MAE model | MAE baseline | WAPE model | WAPE baseline |
|---|---|---|---|---|
| All products | **78.2** | 84.9 | **52.9%** | 57.5% |
| A | 94.9 | 100.9 | 51.0% | 54.2% |
| B | 53.3 | 60.4 | 60.5% | 68.6% |
| C | 57.8 | 66.2 | 54.6% | 62.5% |

MAE is in units per product per week; the average product sold 147.7 units a week in the test window. The model is ahead of the baseline in 11 of the 12 forecast weeks.

**Prediction range.** The 10th to 90th percentile band held the actual value in **68.6%** of product-weeks (target 80%), mean width 220 units. The range is too narrow and should be read as a guide.

**Model choice.** The training objective was chosen on a validation window (12 weeks before the cutoff): absolute error 60.2 MAE, squared error 79.4, squared error on log(1 + units) 61.1. The test window was not used for this choice. Extra seasonal features and three hyperparameter sets changed validation MAE by under 1 unit, so the simple setting was kept.

**Honest reading.** Weekly demand per product is lumpy (wholesale customers), so even a good model has WAPE near 60%. The gain over a 4-week average is real but modest (5% over 12 weeks, 8% next week). Dataset is one retailer over two years, so the model saw only one Christmas season to learn from.

## Inventory logic (unit-tested, `tests/test_inventory.py`)

`safety stock = z x sigma(weekly demand, last 26 weeks) x sqrt(lead weeks)`; `reorder point = forecast over the lead time + safety stock`; `order quantity = max(0, forecast over lead + review weeks + safety stock - stock on hand)`. At the defaults (95% service level, 2-week lead time, 1-week review) 106 of 400 products are at or below their reorder point and 50 more are on watch, with a suggested order value of £45,833. Stock levels are **simulated** (the dataset has none): weeks of cover drawn uniformly from 1 to 12 with seed 42, so these counts show the rules working, not a real warehouse.

## Engineering checks

| Check | Result |
|---|---|
| `pytest` | 28 tests pass and 6 browser tests are skipped without `E2E_BASE_URL` (formulas, no-leakage feature test, API, rate limit, lede, pages) on SQLite |
| `ruff check` | clean |
| Recalculating all 400 reorder rows after a settings change | median 1.3 ms |
| Product page database query (from a laptop to Neon Singapore) | median 855 ms (network-bound) |
| Memory (local, all pages opened) | 182 MB peak, under Render's 512 MB |
| Live URL | `/health`, pages, `/docs`, CSV export verified with curl on Render |
