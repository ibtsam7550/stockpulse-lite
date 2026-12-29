from functools import lru_cache
from pathlib import Path
import joblib, pandas as pd
ROOT = Path(__file__).parent
orders = pd.read_csv(ROOT / "data/orders.csv.gz", dtype={"Invoice": str})
items = pd.read_csv(ROOT / "data/items.csv.gz", dtype={"StockCode": str})
@lru_cache
def regression():
    """The saved regression models, loaded once and shared (memory matters on a free server)."""
    return joblib.load(ROOT / "data/models.joblib")

def filt(df, start="", end="", country=""):
    if start: df = df[df.Month >= start]
    if end: df = df[df.Month <= end]
    return df[df.Country == country] if country else df
def kpis(o):
    n = len(o); r = float(o.revenue.sum())
    return {"revenue": round(r, 2), "orders": n, "units": int(o.units.sum()),
            "avg_order_value": round(r / n, 2) if n else 0, "customers": int(o.Customer.nunique())}
def products(i):
    return i.groupby(["StockCode", "Description"], as_index=False)[["revenue", "units", "orders"]].sum().round(2)
