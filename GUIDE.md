# StockCast — Guide (textbook + interview manual)

## 1. The problem in plain words
A retailer wants to stock enough of every product so customers can buy it, but not so much that cash is locked in boxes. Two decisions matter: **how much will we sell** in the coming weeks (forecasting) and **when and how much to order** given that suppliers take time to deliver (inventory policy). Get the first wrong and you run out of best-sellers or pile up slow items. StockCast does both and shows the reasoning.

## 2. What the app does (screen by screen)
- **Overview:** a masthead with a dateline, planning controls, a lede written from the real numbers by a template (no language model), three figures (products to reorder, order value, forecast error), an annotated chart of total weekly demand with a "Forecast →" rule, and the biggest reorder items.
- **Reorder list:** the hero table: product, class, stock, reorder point, suggested order, days of cover, status word, order value. Tabs for Reorder now / Watch / All. Export CSV. The formulas are footnotes.
- **Products:** search a product; chart of the last 52 weeks of sales, a 12-week backtest and the next 10 weeks of forecast with a 10th to 90th percentile band; stock editor.
- **ABC analysis:** a lede and two charts on how concentrated revenue is.
- **Model:** the evidence: backtest by class, error by horizon week, loss function choice, limits.

### Design choices
An editorial finance style, like a weekly briefing in a financial newspaper: the text leads and the charts explain themselves. A serif masthead ("StockCast" in Source Serif 4) with a dateline built from the data ("week ending 4 Dec 2011"), a 2 px ink rule and section links replace the sidebar. There are no cards or shadows: columns, hairline rules and whitespace do the grouping. Claret (`#8B1E3F`, `#D45A7A` in the night edition) is used only for the forecast and for things that need action; navy is kept for a second series. Charts have no legend box: lines are labelled at their ends, a vertical rule marks "Forecast →", one note marks the highest recent week, and every chart has a source line. Each page ends with numbered notes on method and limits, which is where the honest caveats live. Numbers use tabular lining figures. Motion is limited to a 180 ms fade-in and a 500 ms line draw, and is off with `prefers-reduced-motion`. The light version is the "day edition" and the dark one the "night edition".

## 3. Architecture
One Python process: FastAPI (`/api/v1`) with NiceGUI pages. Training is offline: `prepare_data` → `train` → `load_db` puts products, history and forecasts in Neon Postgres, so the live app is light (no ML libraries at runtime, 182 MB memory). Services read 400 products and the future forecast matrix into memory and recompute reorder numbers with vectorised pandas (about 1 ms) whenever the controls change.

```
UCI xlsx → clean + weekly units per product → features → LightGBM (p10, p50, p90)
          → forecasts table → inventory.reorder_table(service level, lead time, review) → UI / API / CSV
```

## 4. Every tool and why
| Tool | Why |
|---|---|
| pandas / numpy | cleaning one million lines, weekly aggregation, vectorised inventory maths |
| LightGBM | fast gradient boosting; one global model across 400 products; supports absolute-error and quantile objectives |
| Neon Postgres + SQLAlchemy + Alembic | products, sales history, forecasts; editable stock; versioned schema |
| FastAPI | JSON API, CSV export, automatic `/docs` |
| NiceGUI + ECharts + AG Grid | planner UI with live recalculation, forecast band chart, sortable table |
| Docker + Render | one container, free tier |
| pytest + ruff + GitHub Actions | tests (including a no-leakage test) and lint |

## 5. Data
UCI Online Retail II: invoice lines of a UK online gift retailer, Dec 2009 to Dec 2011 (1,067,371 lines): invoice, stock code, description, quantity, date, price, customer, country. Cleaning rules and counts are in RESULTS. Key choices: drop cancelled invoices (start with "C"), non-positive quantity or price, non-product codes (postage, fees), missing descriptions, and 30 single lines above 5,000 units (one-off bulk buys). Aggregate to Monday-start weeks, drop the two partial edge weeks, keep the top 400 products by revenue that still sell and have at least 60 weeks of history, and fill weeks with no sales with zero (no sales means zero demand).

## 6. Model / AI logic in depth
**Target and features.** Predict units sold in week *t* for each product. Features use only weeks before *t*: lags (1, 2, 4, 8, 52 weeks), rolling mean and standard deviation over 4, 8 and 12 weeks, the average of the 7 weeks around the same week last year, a year-on-year ratio, week of year, month, a Christmas-season flag, and product-level statistics (mean, standard deviation, share of zero weeks) **computed on the training window only**.

**One global model.** Instead of 400 small models, one LightGBM model learns from all products, which gives it enough data and lets slow products borrow patterns from similar ones. Product statistics tell it which product it is looking at.

**Time-based split and leakage.** Random splitting would let the model see next week's data while predicting last week: that is leakage and gives fake accuracy. We train on weeks up to 11 Sep 2011 and test on the last 12 weeks. A unit test proves features for week *t* do not change if later weeks change.

**Loss function.** Demand is lumpy; a few huge weeks make squared error chase outliers. Absolute error (L1) directly minimises MAE and won on a validation window (60.2 vs 79.4 for squared error).

**Recursive forecasting.** To forecast 12 weeks, predict week 1, write it into the history, then build features for week 2 from it, and so on. It is how a planner uses the model, and it is harder than one-step-ahead (MAE 88.0 vs 78.2).

**Prediction range.** Two more models with quantile loss predict the 10th and 90th percentile. A well-calibrated 10 to 90 band should contain 80% of actuals; ours contains 68.6%, so it is slightly overconfident.

**Baseline.** The mean of the last 4 weeks held flat. A model must beat a simple rule to justify its complexity. It does, by 4.9% on 12-week MAE.

**Metrics.** MAE: average absolute error in units. WAPE: total absolute error divided by total units (a percentage that is not distorted by small products).

**Inventory logic.** Let *L* be the lead time and *R* the review period in weeks, *z* the service-level z-score (95% gives 1.645), σ the standard deviation of weekly demand.
- Safety stock = z × σ × √L (buffer for demand being higher than forecast).
- Reorder point = forecast demand over L + safety stock.
- Order quantity = max(0, forecast over L + R + safety stock − stock on hand).
- ABC: A = products that make the first 80% of revenue, B = next 15%, C = last 5%.

## 7. Results
See [RESULTS.md](RESULTS.md). Model MAE 88.0 vs 92.5 (12 weeks ahead), 78.2 vs 84.9 (next week); WAPE 59.6% vs 62.6%; gain largest for C products (11%) and smallest for A (3%); range coverage 68.6%.

## 8. Code tour
| File | Role |
|---|---|
| `scripts/prepare_data.py` | cleaning and weekly aggregation |
| `app/ml/features.py` | features, shared by training and forecasting |
| `scripts/train.py` | validation choice, backtest, quantile models, final fit, forecasts |
| `scripts/load_db.py` | loads results and simulated stock into Postgres |
| `app/services/inventory.py` | pure inventory formulas |
| `app/services/catalog.py` | cached read models, overview numbers |
| `app/ui/pages/` | overview, reorder, products, abc, model |

```python
# inventory.reorder_table (core idea)
z = NormalDist().inv_cdf(service_level)
safety = z * sigma * sqrt(lead)
rop = forecast[:, :lead].sum(axis=1) + safety
qty = np.maximum(0, np.ceil(forecast[:, :lead + review].sum(axis=1) + safety - stock))
status = np.where(stock <= rop, "reorder", np.where(stock <= 1.5 * rop, "watch", "ok"))
```

## 9. STAR story (about 90 seconds)
**Situation:** For an e-commerce interview I wanted a forecasting project that ends in a business decision, not a chart. **Task:** forecast weekly demand for hundreds of products and say when and how much to reorder. **Action:** I cleaned a million retail transactions, built lag and seasonal features, trained one global LightGBM model with quantile ranges, split strictly by time to avoid leakage, and compared it with a 4-week average. I turned forecasts into safety stock, reorder points and order quantities with controls for service level and lead time, and shipped a planner UI. **Result:** 12-week MAE 88.0 vs 92.5 and next-week 78.2 vs 84.9 on weeks the model never saw; I report that the gain is modest, the range is slightly narrow and stock levels are simulated.

## 10. Interview questions with model answers

**Basics**
1. *What does StockCast do?* Forecasts weekly demand per product with a range, and converts it into reorder point, safety stock and suggested order quantity.
2. *What data?* UCI Online Retail II: about one million invoice lines of a UK online retailer over two years, 400 products kept.
3. *Why weekly?* Daily sales per product are very sparse; weekly smooths noise and matches how replenishment is planned.
4. *Why a baseline?* To show the model adds value. The 4-week average is what many planners do by hand.
5. *What is ABC analysis?* Ranking products by revenue: A products (first 80% of revenue) deserve the most attention, C products (last 5%) the least.

**Modelling**
6. *Why one global model?* More data per parameter, slow products borrow patterns, one model to maintain. Product statistics identify each series.
7. *What is leakage and how did you avoid it?* Using information from the future. Strict time split, features from earlier weeks only, product statistics computed on the training window; a unit test changes future weeks and checks features do not move.
8. *Why L1 loss?* Demand has a few huge weeks; L1 minimises MAE and is robust. It won on validation (60.2 vs 79.4 for L2).
9. *How do you forecast 12 weeks with lag-1 features?* Recursively: predict a week, add it to history, repeat. Errors can compound, so it is evaluated that way, not only one step ahead.
10. *Why do the model and baseline differ so little?* Demand is lumpy; wholesale orders create spikes nobody can predict from history. Gain is 4.9% (12 weeks) and 7.8% (next week).
11. *Where does the model help most?* In relative terms on C products (11%) and B products (6%); least on A (3%), where large orders dominate.
12. *What would improve it?* Price and promotion data, stock-out flags to correct censored demand, customer-segment features, and more years for seasonality.
13. *How did you get the prediction range and is it good?* Quantile models for the 10th and 90th percentiles. Coverage is 68.6% vs 80% target, so it is overconfident; conformal calibration would fix that.
14. *MAE vs WAPE?* MAE is in units; WAPE is total error over total sales, comparable across groups.
15. *Why did you remove bulk lines over 5,000 units?* 30 lines are one-off wholesale buys; they would dominate MAE and teach the model about events that cannot be forecast. It is a documented choice.

**Inventory**
16. *Explain safety stock.* Buffer against demand variation during the lead time: z × σ × √L. A higher service level raises z; a longer lead time raises √L.
17. *Why square root of lead time?* Variances of independent weeks add, so standard deviation grows with the square root of the number of weeks.
18. *What is the reorder point?* Expected demand during the lead time plus safety stock; order when stock reaches it.
19. *What does the service level mean?* The target probability of not running out during a replenishment cycle. 95% gives z = 1.645.
20. *Why does the review period matter?* If you only check weekly, an order must also cover the weeks until the next chance to order.
21. *Limitation of your safety stock?* σ of weekly demand includes lumpy wholesale spikes and seasonal swings, so it overstates risk for steady items. Forecast-error σ would be better.
22. *Stock levels are simulated; is that acceptable?* The dataset has none. I say so in the app, README and results; the rules and the unit tests are real, the stock counts illustrate them.

**Engineering**
23. *Why precompute forecasts and store them in Postgres?* The live app stays light (no ML libraries, 182 MB) and responses are fast; retraining is a batch job.
24. *How would this go to production?* Nightly pipeline: ingest sales, retrain or just forecast, load forecasts; monitor error by class; alert when error drifts.
25. *How do you test the inventory logic?* Pure functions with unit tests for each formula, bounds and monotonicity (higher service level, longer lead time raise the reorder point).
26. *How does the UI recalculate so fast?* 400 products, one vectorised pandas pass, about 1 ms.

**The three most instructive errors**
27. *Text said the model was best for A products.* I wrote it before reading the table; the table shows the smallest gain for A (3.4%) and the biggest for C (11.3%). I rewrote it from the numbers. Lesson: write interpretation after the data, and never from expectation.
28. *The model beat the baseline by only 5%.* I tried extra seasonal features and three hyperparameter sets, judging on the validation window only; validation MAE moved by 0.2. I stopped, kept the simple model, and reported the modest gain with the interval coverage shortfall. Lesson: a negative result is a result; do not tune on the test set to look better.
29. *A scripted patch silently did nothing.* `ruff format` had reflowed the line I searched for, so the table kept truncated headers. Fix: read the file, patch the actual text, assert on replacements. Lesson: automated edits must fail loudly.

## 11. Coding / pseudo-code questions

**a) Weekly demand per product with zero-filled weeks**
```python
weekly = df.groupby(["code", "week"], as_index=False).units.sum()
idx = pd.date_range(start, end, freq="7D")
full = weekly.set_index("week").groupby("code").apply(lambda g: g.reindex(idx, fill_value=0))
```

**b) Lag and rolling features without leakage**
```python
g = df.groupby("code").units
df["lag_1"] = g.shift(1)
df["roll_mean_4"] = g.shift(1).rolling(4).mean()      # shift first: week t must not see itself
```

**c) Time-based split**
```python
cut = weeks.max() - pd.Timedelta(weeks=12)
train, test = df[df.week < cut], df[df.week >= cut]
```

**d) WAPE**
```python
wape = np.abs(actual - pred).sum() / actual.sum()
```

**e) Safety stock and reorder point**
```python
z = NormalDist().inv_cdf(0.95)
safety = z * sigma_weekly * sqrt(lead_weeks)
reorder_point = forecast[:lead_weeks].sum() + safety
```

**f) ABC classes**
```python
r = revenue.sort_values(ascending=False)
share_before = r.cumsum().shift(fill_value=0) / r.sum()
cls = np.where(share_before < .80, "A", np.where(share_before < .95, "B", "C"))
```

## 12. How this scales, and honest limitations
Scale: a batch pipeline per night; thousands of products fit one LightGBM model; store forecasts in Postgres; add a queue for retraining. Limits: simulated stock; one retailer and two years; modest gain over a simple baseline; range too narrow; demand is censored by past stock-outs; no promotions or prices as features.

## 13. Glossary
- **MAE / WAPE:** mean absolute error in units / total absolute error over total units.
- **Lag feature:** the value from k weeks earlier.
- **Rolling mean:** the average over the last k weeks.
- **Leakage:** training features that contain information from the future.
- **Quantile model:** predicts a percentile (for example the 90th) instead of the average.
- **Recursive forecast:** predict one step, feed it back as history, repeat.
- **Service level:** target probability of not stocking out in a cycle.
- **Safety stock / reorder point / lead time / review period:** buffer stock / stock level that triggers an order / delivery delay / time between orders.
- **ABC analysis:** ranking products by revenue contribution (80 / 15 / 5).
- **Global model:** one model trained across many series.
