"""Clean UCI Online Retail II and aggregate to weekly demand per product.

Run: python -m scripts.prepare_data
Writes data/processed/weekly.csv.gz (stock_code, description, week_start, units, revenue) and eval/outputs/data_summary.json.
"""

import json
import re
from pathlib import Path

import pandas as pd

RAW = Path("data/raw/online_retail_II.xlsx")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
TOP_N = 400  # products kept, by revenue
MIN_WEEKS = 60  # minimum span of weekly history
MAX_LINE_QTY = 5000  # single order lines above this are one-off wholesale bulk buys
NON_PRODUCT = re.compile(
    r"^(POST|D|M|DOT|BANK CHARGES|C2|CRUK|PADS|AMAZONFEE|S|B|TEST\d*|GIFT.*|ADJUST\d*|SAMPLES|m)$", re.I
)


def main() -> None:
    sheets = pd.read_excel(RAW, sheet_name=None, dtype={"StockCode": str, "Invoice": str})
    df = pd.concat(sheets.values(), ignore_index=True)
    s: dict = {"raw_rows": int(len(df))}
    df = df.rename(
        columns={
            "Invoice": "invoice",
            "StockCode": "stock_code",
            "Description": "description",
            "Quantity": "qty",
            "InvoiceDate": "ts",
            "Price": "price",
        }
    )
    df["invoice"] = df["invoice"].astype(str)
    df = df[~df["invoice"].str.startswith("C")]
    s["after_drop_cancelled"] = int(len(df))
    df = df[(df["qty"] > 0) & (df["price"] > 0)]
    s["after_drop_nonpositive"] = int(len(df))
    df["stock_code"] = df["stock_code"].astype(str).str.strip().str.upper()
    df = df[~df["stock_code"].str.match(NON_PRODUCT)]
    df = df[df["stock_code"].str.match(r"^\d{5}")]  # real products start with a 5-digit code
    s["after_drop_non_products"] = int(len(df))
    df = df.dropna(subset=["description"])
    s["after_drop_missing_description"] = int(len(df))
    big = df["qty"] > MAX_LINE_QTY
    s["bulk_lines_removed"] = int(big.sum())
    df = df[~big]
    df["revenue"] = df["qty"] * df["price"]
    # Monday-start weeks; the first and last weeks of the data are partial, so drop them
    df["week_start"] = df["ts"].dt.to_period("W-SUN").dt.start_time.dt.normalize()
    weeks = sorted(df["week_start"].unique())
    first, last = weeks[0], weeks[-1]
    df = df[(df["week_start"] > first) & (df["week_start"] < last)]
    desc = df.groupby("stock_code")["description"].agg(lambda x: x.value_counts().index[0])
    rev = df.groupby("stock_code")["revenue"].sum().sort_values(ascending=False)
    span = df.groupby("stock_code")["week_start"].agg(["min", "max"])
    all_weeks = pd.date_range(df["week_start"].min(), df["week_start"].max(), freq="7D")
    s["weeks"] = len(all_weeks)
    s["date_range"] = [str(all_weeks[0].date()), str(all_weeks[-1].date())]
    s["products_before_filter"] = int(rev.shape[0])
    recent_cut = all_weeks[-9]
    ok = span[(span["max"] >= recent_cut) & ((span["max"] - span["min"]).dt.days / 7 >= MIN_WEEKS)].index
    keep = [c for c in rev.index if c in ok][:TOP_N]
    s["products_kept"] = len(keep)
    wk = (
        df[df["stock_code"].isin(keep)]
        .groupby(["stock_code", "week_start"])
        .agg(units=("qty", "sum"), revenue=("revenue", "sum"))
        .reset_index()
    )
    frames = []
    for code, g in wk.groupby("stock_code"):
        idx = pd.date_range(g["week_start"].min(), all_weeks[-1], freq="7D")  # zeros from first sale to the end
        g = g.set_index("week_start").reindex(idx).fillna({"units": 0, "revenue": 0.0})
        g["stock_code"] = code
        g["description"] = desc[code]
        frames.append(g.rename_axis("week_start").reset_index())
    out = pd.concat(frames, ignore_index=True)
    out["units"] = out["units"].astype(int)
    out.to_csv(OUT / "weekly.csv.gz", index=False)
    s["weekly_rows"] = int(len(out))
    s["share_of_revenue_kept_pct"] = round(100 * float(rev[keep].sum() / rev.sum()), 1)
    s["share_zero_weeks_pct"] = round(100 * float((out["units"] == 0).mean()), 1)
    Path("eval/outputs/data_summary.json").write_text(json.dumps(s, indent=2), encoding="utf-8")
    print(json.dumps(s))


if __name__ == "__main__":
    main()
