# StockPulse Lite: Small Business Sales Intelligence
Tools and Techniques in Data Science · Dr. Muhammad Nadeem Majeed
Muhammad Ibtsam ul Haq (MSDSF26M008) · Rimsha Mukhtiar (MSDSF26M002)

**Live dashboard:** [LIVE URL](https://stockpulse-lite-1.onrender.com) · **Backend:** [BACK-END URL](https://stockpulse-lite-c4ct.onrender.com)

## Problem and features
A small retailer needs to know what sells, what is slowing down and what next month may bring. StockPulse offers sales KPIs with date and country filters, searchable tables, a product performance report (ABC grades, declining products, watchlist, CSV export), 16 Python charts, a revenue forecast with a range, a sell / no-sell classifier and an assistant that shows its sources.

## Dataset
[Online Retail II UCI](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci), originally [UCI](https://archive.ics.uci.edu/dataset/502/online+retail+ii), CC BY 4.0.

## Architecture
Kaggle CSV → pandas cleaning → EDA (Matplotlib/Seaborn) → scikit-learn → FastAPI → React + Recharts.
RAG (LangGraph): analytics tools → LangChain chunks, Gemini embeddings, FAISS → evidence check → Gemini answer. Offline fallback: TF-IDF search.

## Setup (Python 3.12+, Node 18+)
1. `python3 -m venv .venv && . .venv/bin/activate`
2. `pip install -r backend/requirements.txt -r requirements-dev.txt`
3. `cd backend && python eda.py && python train.py && python clf.py`
4. `cp .env.example .env`, add your `GOOGLE_API_KEY`, then `uvicorn main:app --port 8000`
5. In a second terminal: `cd frontend && npm install && VITE_API_URL=http://localhost:8000 npm run dev`

The cleaned data is included. To rebuild it from the raw file, run `python fetch.py && python prep.py` in `backend`.

Docker: `docker build -t stockpulse backend && docker run -p 8000:8000 --env-file backend/.env stockpulse`

## API
Interactive documentation at `/docs`. Main paths: /healthz, /api/kpis, /api/chart, /api/products, /api/orders, /api/export, /api/report, /api/watchlist, /api/predict, /api/sell, /api/models, /api/classify, /api/chat.

## Tests
`python -m pytest -q tests` (9 tests)

## Results
<!-- results -->
Test months: 2011-09, 2011-10, 2011-11

### Revenue regression
| Model | MAE | RMSE | R2 |
| --- | --- | --- | --- |
| Naive baseline | 181.7 | 614.09 | 0.591 |
| Linear Regression | 220.45 | 649.7 | 0.542 |
| Ridge (log scale) | 184.28 | 689.11 | 0.484 |
| Huber (robust linear) | 185.36 | 661.61 | 0.525 |
| Random Forest | 171.87 | 590.67 | 0.621 |
| Gradient Boosting | 171.5 | 666.97 | 0.517 |
| Ensemble | 170.71 | 625.48 | 0.575 |

Ensemble (chosen on validation) has test MAE £170.71 against £181.7 for the naive baseline: it is better.

### Will the product sell? (classification)
| Model | accuracy | precision | recall | f1 |
| --- | --- | --- | --- | --- |
| Baseline (same as last month) | 0.882 | 0.817 | 0.817 | 0.817 |
| Decision Tree | 0.886 | 0.829 | 0.808 | 0.818 |
| KNN | 0.883 | 0.822 | 0.807 | 0.815 |
| Logistic Regression | 0.885 | 0.824 | 0.811 | 0.817 |
| Random Forest | 0.888 | 0.827 | 0.823 | 0.825 |
<!-- /results -->

## Screenshots
![Home](screenshots/home.png)
![Product report](screenshots/report.png)
![Charts](screenshots/visuals.png)
![Prediction](screenshots/prediction.png)
![AI Assistant](screenshots/AI%20Assistant.png)

## Limitations
No category, cost, profit or stock fields. Data ends in December 2011 (partial month). One retailer only. AI coding assistants were used, as the course permits.
