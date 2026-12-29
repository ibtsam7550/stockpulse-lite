"""Writes REPORT.md from the real outputs and copies the results into README.md."""
import json, joblib, pandas as pd, store
D, root = store.ROOT / "data", store.ROOT.parent
log = json.loads((D / "cleaning_log.json").read_text())
found = json.loads((store.ROOT / "static/figures/findings.json").read_text())
reg, clf = joblib.load(D / "models.joblib")["info"], joblib.load(D / "clf.joblib")["info"]
def md(rows):
    h = list(rows[0]); line = lambda v: "| " + " | ".join(map(str, v)) + " |"
    return "\n".join([line(h), line(["---"] * len(h))] + [line(r.values()) for r in rows])
r = md([{"Model": m, **v} for m, v in reg["test"].items()])
c = md([{"Model": m, **{k: round(v[k], 3) for k in ("accuracy", "precision", "recall", "f1")}} for m, v in clf["test"].items()])
base = reg["test"]["Naive baseline"]["MAE"]; best = reg["test"][reg["best"]]["MAE"]
verdict = f"{reg['best']} (chosen on validation) has test MAE £{best} against £{base} for the naive baseline: it is {'better' if best < base else 'NOT better'}."
results = f"Test months: {', '.join(reg['test_months'])}\n\n### Revenue regression\n{r}\n\n{verdict}\n\n### Will the product sell? (classification)\n{c}"
(root / "REPORT.md").write_text(f"""# StockPulse Lite: project report
## Problem
Help a small retailer see revenue, strong and weak products, customer and country patterns, and estimate next month's sales.
## Data
Online Retail II (UCI / Kaggle, CC BY 4.0). Raw rows {log['raw_rows']:,}; clean rows {log['clean_rows']:,}; revenue £{log['revenue_gbp']:,.0f}.
## Cleaning
""" + "\n".join(f"- {k[8:]}: {v:,} rows removed" for k, v in log.items() if k.startswith("removed_")) + """
Cancelled invoices are excluded, not netted against sales, so revenue is gross. """ + f"They amount to £{log['returns_value_gbp']:,.0f} in {log['returns_lines']:,} lines." + """ Rows without a customer ID are kept for revenue.
## Findings
""" + "\n".join(f"- **{f['title']}**: {f['finding']}" for f in found) + f"""
## Method
Features use only earlier months. Chronological training, validation and test. Regression: MAE, RMSE, R2. Classification: accuracy, precision, recall, F1.
## Results
{results}
## Forecast uncertainty
The range shown with a forecast is the 80th percentile of validation errors for products of a similar size. On the test months it covered {reg['coverage'][reg['best']]}% of cases for {reg['best']}, below the 80% aimed for.
## RAG
A LangGraph workflow runs: analytics tools, retrieval, evidence check, answer. Documents are chunked, embedded with Gemini and searched with FAISS. Exact figures come from pandas tools. Without a Gemini key, or if Google fails, the app uses TF-IDF search and labels the reply as offline.
## Deployment
FastAPI runs as a Render Web Service (Docker) and React as a Render Static Site. Models are trained during the Docker build.
## Errors and limitations
RMSE well above MAE means a few products have large errors. No cost, stock, price-promotion or category fields. The data ends in December 2011.
""")
p = root / "README.md"; s = p.read_text()
a, b = "<!-- results -->", "<!-- /results -->"
p.write_text(s.split(a)[0] + a + "\n" + results + "\n" + b + s.split(b)[1])
print(verdict)
