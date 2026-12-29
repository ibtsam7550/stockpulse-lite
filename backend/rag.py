"""RAG assistant as a small LangGraph workflow:  analytics -> retrieve -> check evidence -> answer.
With a Gemini key: Gemini embeddings + FAISS + Gemini answer.
Without one (or if Google fails): TF-IDF search + exact pandas figures, clearly labelled as offline."""
import os, re
from functools import lru_cache
from typing import TypedDict
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langgraph.graph import StateGraph, START, END
from sklearn.feature_extraction.text import TfidfVectorizer
import store, analytics
load_dotenv(store.ROOT / ".env")

def has_key(): return os.getenv("GOOGLE_API_KEY", "").strip() not in ("", "paste_your_key_here")

@lru_cache
def chunks():
    files = sorted((store.ROOT / "knowledge").glob("*.md"))
    split = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
    return split.create_documents([f.read_text(encoding="utf-8") for f in files], [{"source": f.name} for f in files])

@lru_cache
def index():
    return FAISS.from_documents(chunks(), GoogleGenerativeAIEmbeddings(model=os.getenv("EMBED_MODEL", "models/gemini-embedding-001")))

@lru_cache
def tfidf():
    v = TfidfVectorizer(stop_words="english")
    return v, v.fit_transform([d.page_content for d in chunks()])

def keyword_search(q, k=4):
    v, m = tfidf(); score = (m @ v.transform([q]).T).toarray().ravel()
    return [chunks()[j] for j in score.argsort()[::-1][:k] if score[j] > 0.05]

# ---------- analytics tools: exact numbers, never guessed by the model ----------
@tool
def top_products(start: str = "", end: str = "", country: str = "", n: int = 5, lowest: bool = False) -> str:
    """Exact product revenue from the dataset. start/end are YYYY-MM. lowest=True gives the weakest sellers."""
    p = store.products(store.filt(store.items, start, end, country))
    return p.sort_values("revenue", ascending=lowest).head(min(n, 20)).to_string(index=False)

@tool
def sales_kpis(start: str = "", end: str = "", country: str = "") -> str:
    """Exact revenue (GBP), orders, units, average order value, customers. start/end are YYYY-MM."""
    return str(store.kpis(store.filt(store.orders, start, end, country)))

@tool
def top_countries(start: str = "", end: str = "", n: int = 5) -> str:
    """Exact revenue by country. start/end are YYYY-MM."""
    s = store.filt(store.orders, start, end).groupby("Country").revenue.sum().nlargest(min(n, 20))
    return s.round(2).to_string()

@tool
def slow_movers(country: str = "", n: int = 10) -> str:
    """Products with no sales in the last 3 months of data."""
    return analytics.slow_movers(country).head(min(n, 20)).to_string(index=False)

TOOLS = {t.name: t for t in (top_products, sales_kpis, top_countries, slow_movers)}

def period(q):
    """Simple date reading for offline mode."""
    last = store.orders.Month.max(); y, m = int(last[:4]), int(last[5:])
    if "this quarter" in q: return f"{y}-{(m - 1) // 3 * 3 + 1:02}", last
    if "this month" in q: return last, last
    if "this year" in q: return f"{y}-01", last
    years = re.findall(r"\b(20(?:09|10|11))\b", q)
    return (f"{years[0]}-01", f"{years[-1]}-12") if years else ("", "")

def offline_plan(q):
    q = q.lower(); start, end = period(q)
    country = next((c for c in store.orders.Country.unique() if re.search(rf"\b{re.escape(c.lower())}\b", q)), "")
    low = bool(re.search(r"\b(lowest|least|worst|weakest)\b", q))
    if re.search(r"slow|not selling|dead stock", q) and re.search(r"which|list|show|our", q):
        return [("slow_movers", {"country": country})]
    if re.search(r"(which|top|best|lowest|worst|weakest)\b.*\bproducts?\b", q):
        return [("top_products", {"start": start, "end": end, "country": country, "lowest": low})]
    if re.search(r"(which|top|best)\b.*\bcountr", q): return [("top_countries", {"start": start, "end": end})]
    if re.search(r"how (much|many)|total|our (revenue|sales|orders|aov|average order)|(revenue|sales|orders) (in|for|this)", q):
        return [("sales_kpis", {"start": start, "end": end, "country": country})]
    return []

def llm(): return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), timeout=40, max_retries=2)
def months_note():
    return (f"Data covers {store.orders.Month.min()} to {store.orders.Month.max()} (last month is partial). "
            "'This quarter' means the latest calendar quarter in the data.")

class S(TypedDict, total=False):
    q: str; online: bool; data: str; docs: list; ok: bool; answer: str; steps: list

def analytics_node(s: S):
    if s["online"]:
        plan = llm().bind_tools(list(TOOLS.values())).invoke(
            f"{months_note()}\nCall tools only if the question needs numbers from our sales data.\nQUESTION: {s['q']}")
        calls = [(c["name"], c["args"]) for c in plan.tool_calls]
    else: calls = offline_plan(s["q"])
    data = "\n\n".join(f"{n}({', '.join(f'{k}={v}' for k, v in a.items() if v)})\n{TOOLS[n].invoke(a)}" for n, a in calls if n in TOOLS)
    return {"data": data, "steps": s["steps"] + [f"analytics tools: {', '.join(n for n, _ in calls) or 'not needed'}"]}

def retrieve_node(s: S):
    docs = index().similarity_search(s["q"], k=4) if s["online"] else keyword_search(s["q"])
    return {"docs": docs, "steps": s["steps"] + [f"retrieved {len(docs)} passages ({'FAISS' if s['online'] else 'TF-IDF'})"]}

def check_node(s: S):
    ok = bool(s["data"] or s["docs"])
    return {"ok": ok, "steps": s["steps"] + [f"evidence check: {'passed' if ok else 'insufficient'}"]}

def refuse_node(s: S):
    return {"answer": "I do not have enough evidence in the documents or the sales data to answer this.", "docs": []}

def answer_node(s: S):
    if not s["online"]:
        parts = []
        if s["data"]: parts.append("Figures calculated from the sales data are shown below (GBP).")
        if s["docs"]: parts.append(f"Closest guidance, from [{s['docs'][0].metadata['source']}]:\n{s['docs'][0].page_content}")
        return {"answer": "Offline mode (no Gemini answer).\n\n" + "\n\n".join(parts)}
    docs = "\n\n".join(f"[{d.metadata['source']}] {d.page_content}" for d in s["docs"])
    r = llm().invoke(f"Answer using ONLY the documents and data below. Cite [file] names for document facts. Money is GBP. "
                     f"There is no cost or stock data, so never state profit or stock levels. If the evidence is insufficient, say so clearly.\n"
                     f"{months_note()}\nDOCUMENTS:\n{docs}\nDATA:\n{s['data']}\nQUESTION: {s['q']}")
    return {"answer": str(r.text)}

g = StateGraph(S)
for name, fn in [("analytics", analytics_node), ("retrieve", retrieve_node), ("check", check_node), ("respond", answer_node), ("refuse", refuse_node)]:
    g.add_node(name, fn)
g.add_edge(START, "analytics"); g.add_edge("analytics", "retrieve"); g.add_edge("retrieve", "check")
g.add_conditional_edges("check", lambda s: "respond" if s["ok"] else "refuse")
g.add_edge("respond", END); g.add_edge("refuse", END)
graph = g.compile()

def ask(q):
    online = has_key(); note = "" if online else "No Gemini key is set on the server."
    try: s = graph.invoke({"q": q, "online": online, "steps": []})
    except Exception as e:
        if not online: raise
        print("RAG error, using offline mode:", type(e).__name__, e)
        online, note = False, "Gemini could not be reached (check the key, model name and quota in the server log)."
        s = graph.invoke({"q": q, "online": False, "steps": []})
    return {"answer": s["answer"], "data": s["data"], "steps": s["steps"], "mode": "gemini" if online else "offline", "note": note,
            "sources": [{"file": d.metadata["source"], "text": d.page_content[:260],
                         "url": next(iter(re.findall(r"https?://\S+", (store.ROOT / "knowledge" / d.metadata["source"]).read_text(encoding="utf-8"))), "").rstrip(".,)")}
                        for d in s["docs"]]}
