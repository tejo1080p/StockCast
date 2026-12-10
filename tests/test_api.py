def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_overview_numbers(client):
    o = client.get("/api/v1/overview").json()
    assert o["products"] == 400 and o["to_reorder"] + o["watch"] <= 400 and o["mae_model"] < o["mae_baseline"]


def test_reorder_filters_and_sorts(client):
    rows = client.get("/api/v1/reorder?status=reorder").json()
    assert rows and all(r["status"] == "reorder" for r in rows)
    values = [r["order_value_gbp"] for r in rows]
    assert values == sorted(values, reverse=True)


def test_service_level_changes_the_list(client):
    low = len(client.get("/api/v1/reorder?status=reorder&service_level=0.9").json())
    high = len(client.get("/api/v1/reorder?status=reorder&service_level=0.99").json())
    assert high >= low


def test_lead_time_changes_the_list(client):
    short = len(client.get("/api/v1/reorder?status=reorder&lead_time_weeks=1").json())
    long = len(client.get("/api/v1/reorder?status=reorder&lead_time_weeks=6").json())
    assert long >= short


def test_validation(client):
    assert client.get("/api/v1/reorder?service_level=2").status_code == 422
    assert client.get("/api/v1/reorder?lead_time_weeks=0").status_code == 422
    assert client.get("/api/v1/reorder?status=nope").status_code == 422


def test_csv_export(client):
    r = client.get("/api/v1/reorder.csv")
    assert r.headers["content-type"].startswith("text/csv")
    assert r.text.splitlines()[0].startswith("stock_code,description")


def test_product_detail_and_unknown(client):
    code = client.get("/api/v1/products?q=").json()[0]["stock_code"]
    d = client.get(f"/api/v1/products/{code}").json()
    assert len(d["future"]) == 10 and len(d["backtest"]) == 12 and d["history"]
    assert all(f["p10"] <= f["p50"] <= f["p90"] for f in d["future"])
    assert client.get("/api/v1/products/NOPE").status_code == 404


def test_stock_update_changes_status(client):
    code = client.get("/api/v1/reorder?status=ok").json()[0]["stock_code"]
    assert client.put(f"/api/v1/products/{code}/stock", json={"stock_on_hand": 0}).status_code == 200
    assert client.get(f"/api/v1/products/{code}").json()["status"] == "reorder"
    assert client.put(f"/api/v1/products/{code}/stock", json={"stock_on_hand": -5}).status_code == 422
    assert client.put("/api/v1/products/NOPE/stock", json={"stock_on_hand": 5}).status_code == 404


def test_abc_and_metrics(client):
    a = client.get("/api/v1/abc").json()
    assert sum(a["products"].values()) == 400
    assert client.get("/api/v1/model/metrics").json()["chosen_objective"]


def test_pages_render(client):
    for path in ("/", "/reorder", "/products", "/abc", "/model", "/docs"):
        assert client.get(path).status_code == 200, path


def test_stock_update_is_rate_limited(client):
    from app.core.ratelimit import limiter

    limiter.reset()
    code = client.get("/api/v1/products?q=").json()[0]["stock_code"]
    codes = [client.put(f"/api/v1/products/{code}/stock", json={"stock_on_hand": 10}).status_code for _ in range(35)]
    limiter.reset()
    assert codes[:30] == [200] * 30 and 429 in codes[30:]
