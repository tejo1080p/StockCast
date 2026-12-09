"""StockCast product config for the shared design system. Numbers come from eval/outputs/metrics.json."""

from app.core.config import get_settings
from app.services.catalog import load_metrics
from app.ui.theme import NavItem, ProductConfig

MERMAID = """flowchart LR
  D[UCI Online Retail II<br/>1M transactions] --> C[Clean + weekly demand<br/>400 products]
  C --> F[Lag, rolling, season features]
  F --> M[LightGBM global model<br/>median + 10th/90th percentile]
  M --> P[(Neon Postgres<br/>forecasts, history)]
  P --> R[Safety stock, reorder point,<br/>order quantity]
  R --> U[Overview, reorder list,<br/>product page, ABC]
"""


def product_config() -> ProductConfig:
    s = get_settings()
    m = load_metrics()
    results = []
    if m:
        h = m["horizon_12w"]
        mod, base = h["model"]["overall"], h["baseline_ma4"]["overall"]
        results = [
            ("12-week MAE, model vs 4-week average", f"{mod['mae']:.1f} vs {base['mae']:.1f} units"),
            ("12-week WAPE, model vs 4-week average", f"{mod['wape_pct']:.1f}% vs {base['wape_pct']:.1f}%"),
            (
                "Next-week MAE, model vs 4-week average",
                f"{m['one_step']['model']['overall']['mae']:.1f} vs {m['one_step']['baseline_ma4']['overall']['mae']:.1f} units",
            ),
        ]
    return ProductConfig(
        name="StockCast",
        tagline="What will sell, when to reorder, and how much.",
        icon="inventory_2",
        accent="#6366F1",
        accent_strong="#4F46E5",
        default_dark=True,
        nav=[
            NavItem("/", "Overview", "dashboard"),
            NavItem("/reorder", "Reorder list", "playlist_add_check"),
            NavItem("/products", "Products", "search"),
            NavItem("/abc", "ABC analysis", "stacked_bar_chart"),
            NavItem("/model", "Model", "query_stats"),
        ],
        github_url=s.github_url,
        guide_url=s.guide_url,
        about_problem=(
            "An inventory planner must not run out of best-sellers or bury cash in slow items. StockCast forecasts weekly "
            "demand for 400 products from two years of retail sales, gives a range around each forecast, and turns it into "
            "a reorder point, safety stock and an order quantity for the service level and lead time you choose."
        ),
        about_mermaid=MERMAID,
        about_stack=[
            "Python 3.12",
            "FastAPI",
            "NiceGUI",
            "LightGBM",
            "pandas",
            "Neon Postgres",
            "SQLAlchemy",
            "ECharts",
            "AG Grid",
            "Docker",
            "Render",
        ],
        about_results=results,
    )
