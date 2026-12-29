"""Raw Kaggle file -> two small clean tables (orders, items)."""
from pathlib import Path
import json, pandas as pd
D = Path(__file__).parent / "data"
files = [*D.glob("raw/*.csv"), *D.glob("raw/*.xlsx")]
assert files, "Put online_retail_II.csv in backend/data/raw/"
def read(f):
    if f.suffix == ".csv": return pd.read_csv(f, encoding_errors="replace", dtype={"Invoice": str, "StockCode": str})
    return pd.concat(pd.read_excel(f, sheet_name=None, dtype={"Invoice": str, "StockCode": str}).values())
df = pd.concat([read(f) for f in files]).rename(columns={"InvoiceNo": "Invoice", "UnitPrice": "Price", "CustomerID": "Customer ID"})
log = {"raw_rows": len(df), "columns": list(df.columns), "missing": {k: int(v) for k, v in df.isna().sum().items()}}
def keep(name, mask):
    global df
    log["removed_" + name] = int((~mask).sum()); df = df[mask]
keep("duplicates", ~df.duplicated())
# Returns policy: cancellation invoices (number starts with "C") are NOT sales. They are removed, not netted off,
# so revenue is GROSS sales. Their size is logged so the effect stays visible.
c = df[df.Invoice.astype(str).str.startswith("C")]
log["returns_lines"] = int(len(c)); log["returns_value_gbp"] = round(float(-(c.Quantity * c.Price).sum()), 2)
keep("cancelled", ~df.Invoice.astype(str).str.startswith("C"))
keep("bad_qty_price", (df.Quantity > 0) & (df.Price > 0))
keep("non_product", df.StockCode.astype(str).str.match(r"^\d{5}"))
keep("outliers", (df.Quantity <= 10000) & (df.Price <= 1000))
df = df.assign(Date=pd.to_datetime(df.InvoiceDate), Revenue=df.Quantity * df.Price,
               StockCode=df.StockCode.str.upper(), Description=df.Description.fillna("UNKNOWN").str.strip())
df = df.assign(Month=df.Date.dt.strftime("%Y-%m"), Weekday=df.Date.dt.day_name(), Hour=df.Date.dt.hour)
log.update(clean_rows=len(df), revenue_gbp=round(float(df.Revenue.sum()), 2), last_date=str(df.Date.max()))
o = df.groupby("Invoice", as_index=False).agg(
    Month=("Month", "first"), Country=("Country", "first"), Weekday=("Weekday", "first"), Hour=("Hour", "first"),
    Customer=("Customer ID", "first"), revenue=("Revenue", "sum"), units=("Quantity", "sum"))
i = df.groupby(["Month", "Country", "StockCode"], as_index=False).agg(
    revenue=("Revenue", "sum"), units=("Quantity", "sum"), orders=("Invoice", "nunique"))
i["Description"] = i.StockCode.map(df.groupby("StockCode").Description.first())
o.to_csv(D / "orders.csv.gz", index=False); i.to_csv(D / "items.csv.gz", index=False)
(D / "cleaning_log.json").write_text(json.dumps(log, indent=2)); print(json.dumps(log, indent=2))
