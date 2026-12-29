import json, os, numpy as np, pandas as pd
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import ml, rag, store, analytics
from extra import router

app = FastAPI(title="StockPulse Lite")
app.add_middleware(CORSMiddleware, allow_origins=[u.strip().rstrip("/") for u in (os.getenv("FRONTEND_URL") or "*").split(",")], allow_methods=["*"], allow_headers=["*"])
app.include_router(router)
M = store.regression()
R, U = ml.matrices(store.items); X = ml.features(R, U, R.shape[1])
NAMES = store.items.groupby("StockCode").Description.first()
o_ = lambda s, e, c: store.filt(store.orders, s, e, c)
i_ = lambda s, e, c: store.filt(store.items, s, e, c)

@app.get("/healthz")
def health(): return {"status": "ok"}

@app.get("/api/meta")
def meta():
    return {"months": sorted(store.orders.Month.unique().tolist()), "countries": sorted(store.orders.Country.unique().tolist())}

@app.get("/api/kpis")
def kpis(start="", end="", country=""): return store.kpis(o_(start, end, country))

HOW = {"monthly_revenue": "Sum of Quantity x Price per month.", "monthly_orders": "Count of invoices per month.",
       "avg_order_value": "Revenue divided by orders, per month.", "top_products": "Revenue per product, best 10.",
       "low_products": "Revenue per product, weakest 10 that sold.", "countries": "Revenue per country, best 10.",
       "weekday": "Revenue per day of week.", "hour": "Revenue per hour of day.", "repeat_customers": "Identified customers grouped by number of orders."}
@app.get("/api/chart")
def chart(name="monthly_revenue", start="", end="", country=""):
    if name not in HOW: raise HTTPException(404, "Unknown chart")
    o = o_(start, end, country); g = o.groupby("Month").revenue
    if name == "monthly_revenue": s = g.sum()
    elif name == "monthly_orders": s = g.size()
    elif name == "avg_order_value": s = g.mean()
    elif name.endswith("products"):
        p = store.products(i_(start, end, country)).set_index("Description").revenue
        s = p.nlargest(10) if name == "top_products" else p.nsmallest(10)
    elif name == "countries": s = o.groupby("Country").revenue.sum().nlargest(10)
    elif name == "weekday": s = o.groupby("Weekday").revenue.sum().reindex("Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()).fillna(0)
    elif name == "hour": s = o.groupby("Hour").revenue.sum()
    else:
        n = o.dropna(subset=["Customer"]).groupby("Customer").size()
        s = n.clip(upper=11).value_counts().sort_index(); s.index = ["11+" if k == 11 else k for k in s.index]
    return {"how": HOW[name], "data": [{"label": str(k), "value": round(float(v), 2)} for k, v in s.items()]}

def table(df, q, sort, desc, text):
    if q: df = df[df[text].str.contains(q, case=False, regex=False)]
    if sort in df: df = df.sort_values(sort, ascending=not desc)
    return json.loads(df.head(50).to_json(orient="records"))
@app.get("/api/products")
def products(start="", end="", country="", q="", sort="revenue", desc: bool = True):
    return table(store.products(i_(start, end, country)), q, sort, desc, "Description")
@app.get("/api/orders")
def orders(start="", end="", country="", q="", sort="revenue", desc: bool = True):
    return table(o_(start, end, country).round(2), q, sort, desc, "Invoice")
@app.get("/api/export")
def export(start="", end="", country=""):
    return csv_file(store.products(i_(start, end, country)).sort_values("revenue", ascending=False), "products.csv")

def csv_file(df, name):
    return Response(df.to_csv(index=False), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={name}"})
@app.get("/api/watchlist")
def watchlist(country="", q="", sort="revenue", desc: bool = True):
    return table(analytics.slow_movers(country), q, sort, desc, "Description")
@app.get("/api/watchlist/export")
def watchlist_export(country=""): return csv_file(analytics.slow_movers(country), "watchlist.csv")
@app.get("/api/report")
def report(country=""): return analytics.report(country)
@app.get("/api/report/export")
def report_export(country=""): return csv_file(analytics.performance(country), "product_performance.csv")

@app.get("/api/models")
def models(): return M["info"]
@app.get("/api/forecastable")
def forecastable(q=""):
    top = X.sort_values("mean6", ascending=False).index
    return [{"code": c, "name": NAMES[c]} for c in top if q.lower() in f"{c} {NAMES[c]}".lower()][:100]
@app.get("/api/predict")
def predict(code: str, model: str = ""):
    model = model or M["info"]["best"]
    if code not in X.index or model not in M["models"]: raise HTTPException(404, "Unknown product or model")
    y = max(0.0, float(M["models"][model].predict(X.loc[[code]])[0]))
    half = M["info"]["half"][model][int(np.digitize(X.mean6[code], M["info"]["edges"]))]
    return {"model": model, "month": str(pd.Period(R.columns[-1], "M") + 1), "prediction": round(y, 2),
            "naive": round(float(R.loc[code].iloc[-1]), 2), "coverage": M["info"]["coverage"][model],
            "low": round(max(0, y - half), 2), "high": round(y + half, 2),
            "history": [{"label": m, "value": round(float(v), 2)} for m, v in R.loc[code].tail(12).items()]}

class Question(BaseModel): question: str = Field(min_length=2, max_length=500)
@app.post("/api/chat")
def chat(body: Question):
    try: return rag.ask(body.question)
    except Exception as e:
        print("RAG error:", e); raise HTTPException(503, "Assistant unavailable: check GOOGLE_API_KEY, model name and quota (see server log).")

@app.get("/api/insights")
def insights(): return json.loads((store.ROOT / "static/figures/findings.json").read_text())
app.mount("/static", StaticFiles(directory=store.ROOT / "static"), name="static")
dist = store.ROOT.parent / "frontend/dist"
if dist.exists(): app.mount("/", StaticFiles(directory=dist, html=True), name="web")
