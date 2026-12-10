# StockCast review (before the redesign)

| Area | Finding | Severity | Fix | Status |
|---|---|---|---|---|
| Security | `PUT /api/v1/products/{code}/stock` is open and writes to the shared database, and every call rebuilds the in-memory catalogue. Without a limit one client could keep the service busy | medium | 30 requests per minute per client (slowapi), with a test | done |
| Security | The same endpoint has no authentication, so anyone can change the simulated stock of any product. The stock is simulated demo data, not a real warehouse | low | Accepted and noted in the page text; a real deployment would add authentication | accepted |
| Correctness | Input ranges for service level (0.5 to 0.999), lead time (1 to 8) and review period (0 to 2) are checked by the API and return 422 | none | covered by `test_validation` | done |
| Correctness | The shaded forecast range holds 69% of actual weeks, not 80%. The page already says so | none | wording kept next to the chart and in the notes | done |
| Correctness | Adding the 10th and 90th percentiles of 400 products would overstate the range of the total | medium | The new total-demand chart on the overview shows the median forecast only, with a note | done |
| Tests | No browser tests for the reorder tabs, CSV export, product page, theme and About | medium | 6 Playwright tests in `tests/e2e`, run with `E2E_BASE_URL` | done |
| Tests | The new lede and total-demand data were not tested | low | `tests/test_ui_text.py` | done |
| Docs | Test counts in README and RESULTS were out of date | low | Updated from the pytest run | done |
| Data and model | Model and evaluation untouched, so RESULTS numbers (12-week MAE 88.0 vs 92.5) stand | none | none | done |
