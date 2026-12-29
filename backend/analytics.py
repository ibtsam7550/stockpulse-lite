"""Product performance report: ABC grade, year-on-year change and slow movers. All numbers come from the data."""
import json
import numpy as np, pandas as pd
import store

def months():
    """(latest 3 complete months, same 3 months one year earlier). The final month in the data is partial."""
    done = sorted(store.orders.Month.unique())[:-1]
    return done[-3:], [str(pd.Period(m, "M") - 12) for m in done[-3:]]

def slow_movers(country=""):
    """Sold before, but nothing in the last 3 months of data."""
    i = store.filt(store.items, country=country)
    recent = sorted(store.orders.Month.unique())[-3:]
    s = i[~i.StockCode.isin(i[i.Month.isin(recent)].StockCode)]
    p = store.products(s); p["last_sale"] = p.StockCode.map(s.groupby("StockCode").Month.max())
    return p.sort_values("revenue", ascending=False)

def performance(country=""):
    i = store.filt(store.items, country=country); now, before = months()
    total = lambda d: d.groupby("StockCode").revenue.sum()
    p = i.groupby("StockCode").agg(Description=("Description", "first"), revenue=("revenue", "sum"), units=("units", "sum"))
    p = p.sort_values("revenue", ascending=False)
    share_before = (p.revenue.cumsum() - p.revenue) / p.revenue.sum()
    p["grade"] = np.select([share_before < .80, share_before < .95], ["A", "B"], "C")
    p["last_3_months"] = total(i[i.Month.isin(now)]).reindex(p.index).fillna(0)
    p["year_before"] = total(i[i.Month.isin(before)]).reindex(p.index).fillna(0)
    p["change_pct"] = ((p.last_3_months / p.year_before.replace(0, np.nan) - 1) * 100).round(1)
    slow = set(slow_movers(country).StockCode)
    p["status"] = np.select(
        [p.index.isin(slow), (p.year_before == 0) & (p.last_3_months > 0), p.change_pct <= -30, p.change_pct >= 30],
        ["Slow mover", "No sales a year before", "Declining", "Growing"], "Stable")
    return p.round(2).reset_index()

def report(country=""):
    p = performance(country); now, before = months()
    if p.empty: return {"findings": [], "grades": [], "declining": [], "watchlist": []}
    rec = lambda d: json.loads(d.to_json(orient="records"))
    g = p.groupby("grade").agg(products=("StockCode", "size"), revenue=("revenue", "sum"))
    g["share_pct"] = (g.revenue / g.revenue.sum() * 100).round(1)
    a, slow = int((p.grade == "A").sum()), p[p.status == "Slow mover"]
    down = p[(p.grade == "A") & (p.status == "Declining")]
    cur, old = p.last_3_months.sum(), p.year_before.sum()
    findings = [
        f"{a:,} of {len(p):,} products ({a / len(p):.0%}) are grade A and give about 80% of revenue.",
        f"Revenue in {now[0]} to {now[-1]} was £{cur:,.0f}" + (f", {cur / old - 1:+.1%} against {before[0]} to {before[-1]}." if old else "."),
        f"{len(down):,} grade A products fell by 30% or more year on year. Check these first.",
        f"{len(slow):,} products had no sale in the last 3 months of data (they earned £{slow.revenue.sum():,.0f} in total before)."]
    cols = ["StockCode", "Description", "revenue", "last_3_months", "year_before", "change_pct"]
    return {"findings": findings, "grades": rec(g.round(2).reset_index()),
            "declining": rec(down.sort_values("year_before", ascending=False)[cols].head(15)),
            "watchlist": rec(slow[["StockCode", "Description", "revenue", "units"]].head(15))}
