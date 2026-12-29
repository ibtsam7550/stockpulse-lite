import json, joblib, numpy as np
from fastapi import APIRouter, HTTPException
import ml, store
from train import table, T, R, U

router = APIRouter(prefix="/api")
C = joblib.load(store.ROOT / "data/clf.joblib")
REG = store.regression()["models"]
X = ml.features(R, U, T)
rec = lambda df: json.loads(df.to_json(orient="records"))

@router.get("/explore")
def explore():
    o = store.orders
    return {"rows": len(o), "cols": o.shape[1], "head": rec(o.head()), "tail": rec(o.tail()),
            "structure": [{"column": c, "type": str(o[c].dtype), "missing": int(o[c].isna().sum()), "unique": int(o[c].nunique())} for c in o],
            "describe": [{"statistic": i, **r} for i, r in o.describe().round(2).to_dict("index").items()]}
@router.get("/cleaning")
def cleaning(): return json.loads((store.ROOT / "data/cleaning_log.json").read_text())
@router.get("/eda")
def eda():
    o, p = store.orders, store.products(store.items)
    stats = [{"feature": n, "mean": round(float(s.mean()), 2), "median": round(float(s.median()), 2), "min": round(float(s.min()), 2),
              "max": round(float(s.max()), 2), "std": round(float(s.std()), 2)}
             for n, s in [("Order value", o.revenue), ("Units per order", o.units), ("Product revenue", p.revenue), ("Product units", p.units)]]
    corr = p[["revenue", "units", "orders"]].corr().round(2)
    return {"stats": stats, "corr": [{"feature": i, **r} for i, r in corr.to_dict("index").items()]}
@router.get("/classify")
def classify(): return C["info"]
@router.get("/sell")
def sell(code: str):
    if code not in X.index: raise HTTPException(404, "Unknown product")
    out = []
    for n, m in C["models"].items():
        p = float(m.predict_proba(X.loc[[code]])[0, 1])
        out.append({"model": n, "prediction": "Will sell" if p >= .5 else "Will not sell", "probability_of_sale": f"{p:.1%}"})
    return out
@router.get("/actual")
def actual(model: str):
    if model not in REG: raise HTTPException(404, "Unknown model")
    Xte, y = table(range(T - 3, T)); p = np.clip(REG[model].predict(Xte), 0, None)
    top = np.argsort(y)[::-1][:15]
    return {"sample": [{"product": Xte.index[k], "actual": round(float(y[k])), "predicted": round(float(p[k]))} for k in top],
            "within_100": round(float((np.abs(y - p) <= 100).mean()) * 100, 1)}
