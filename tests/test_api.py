import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))
from fastapi.testclient import TestClient
from main import app
api = TestClient(app)
def get(u): r = api.get(u); assert r.status_code == 200, u; return r.json()
def test_filters_change_results():
    c = get("/api/meta")["countries"][0]
    assert get(f"/api/kpis?country={c}")["revenue"] < get("/api/kpis")["revenue"]
def test_tables_and_charts():
    assert get("/api/products") and get("/api/orders") and get("/api/chart?name=weekday")["data"]
def test_predictions():
    code = get("/api/forecastable")[0]["code"]
    assert get(f"/api/predict?code={code}")["prediction"] >= 0 and get(f"/api/sell?code={code}")
def test_bad_input():
    assert api.get("/api/chart?name=nope").status_code == 404
    assert api.post("/api/chat", json={"question": ""}).status_code == 422
def test_report_and_exports():
    r = get("/api/report")
    assert r["findings"] and abs(sum(g["share_pct"] for g in r["grades"]) - 100) < 1
    for u in ("/api/export", "/api/report/export", "/api/watchlist/export"):
        assert api.get(u).headers["content-type"].startswith("text/csv")
def test_kpis_match_orders():
    k = get("/api/kpis")
    assert abs(k["avg_order_value"] - k["revenue"] / k["orders"]) < 0.01
def test_no_future_data_in_features():
    import ml, store
    R, U = ml.matrices(store.items); R2, U2 = R.copy(), U.copy()
    R2.iloc[:, 15:] *= 7; U2.iloc[:, 15:] *= 7          # change the future only
    assert ml.features(R, U, 15).equals(ml.features(R2, U2, 15))
def test_assistant_offline(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    ask = lambda q: api.post("/api/chat", json={"question": q}).json()
    a = ask("Which products generated the most revenue this quarter?")
    assert "top_products" in a["data"] and a["mode"] == "offline"
    assert ask("How do I calculate a reorder point?")["sources"][0]["file"] == "reorder_point.md"
    assert "enough evidence" in ask("What is the capital of France?")["answer"]
def test_online_failure_falls_back(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "invalid-key-for-test")
    import rag
    monkeypatch.setattr(rag, "llm", lambda: (_ for _ in ()).throw(RuntimeError("no network")))
    assert api.post("/api/chat", json={"question": "total revenue"}).json()["mode"] == "offline"
