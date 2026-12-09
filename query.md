### Project 4: StockCast — Demand Forecasting and Inventory Replenishment
Repo: `tejo1080p/StockCast` · New. (Built for an e-commerce interview: HealthKart.)

**Purpose:** an inventory planner sees each product's demand for the coming weeks and is told when and how much to reorder, so best-sellers don't run out and slow items don't pile up.

**Data:** UCI Online Retail II (id 502): about 1 million transactions from a UK online retailer, Dec 2009 – Dec 2011. Clean: drop cancelled invoices (Invoice starting with "C"), non-positive quantity or price, non-product StockCodes (POST, M, BANK CHARGES, etc.), missing descriptions. Aggregate to weekly demand per product. Keep products with enough history (for example top 300–500 by revenue for the dashboard; explain the cut). The dataset has no stock levels: simulate current stock per product reproducibly and say so clearly in the app and README.

**Model**
- Features: lags (1, 2, 4, 8, 52 weeks where available), rolling means and std (4, 8, 12 weeks), week of year, month, holiday-season flag, product-level stats.
- One global gradient boosting model across products (LightGBM if it installs, else scikit-learn HistGradientBoostingRegressor).
- Baseline: moving average (last 4 weeks).
- Time-based split: train on weeks up to a cutoff, test on the last 8–12 weeks. Never random split (explain leakage in the GUIDE).
- Metrics: MAE (primary, as on the resume) and WAPE, model vs baseline, overall and by ABC class.
- Prediction range: quantile models (10th/90th percentile) if time allows; otherwise residual-based range.
- Train locally; store forecasts and stats in Postgres so the app stays light.

**Inventory logic** (lead time L in weeks, service level → z, e.g. 95% → 1.65):
- Safety stock = z × σ(weekly demand) × √L
- Reorder point = average weekly demand × L + safety stock
- Suggested order quantity = max(0, forecast demand over L + review period + safety stock − current stock)
- ABC analysis by revenue: A = top 80% of revenue, B = next 15%, C = last 5%.

**Phase A**
1. Overview: model MAE vs baseline, number of products needing reorder, revenue split by A/B/C.
2. Product page: search box → chart of past weekly sales + forecast + range.
3. Reorder alerts: table of products below reorder point with suggested quantity, sortable.

**Phase B**
4. Settings: service level and lead time controls; everything recalculates.
5. ABC chart and CSV export of the reorder list.

**Evaluation:** MAE and WAPE table in `RESULTS.md` (model vs baseline, by ABC class).

