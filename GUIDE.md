# Deploy and submit: step by step

## 1. GitHub
Create an empty repository named `stockpulse-lite`, then inside this folder:

    git init -b main
    git add .
    git commit -m "Add StockPulse Lite"
    git remote add origin https://github.com/YOURNAME/stockpulse-lite.git
    git push -u origin main

`git status` must never list `.env`. The files `backend/data/*.csv.gz` and `cleaning_log.json` MUST be committed.
The course marks commit history and feature branches. Do the next changes on branches with Pull Requests, for example:
`feature/screenshots` (assistant screenshot and live links), `feature/knowledge` (a new knowledge note), `feature/findings` (your own words in the notebook).
Rimsha should clone the repository and commit her own work from her account.

## 2. Render (by hand)
**Backend**: New > Web Service > your repo. Root Directory `backend`, Language `Docker`, plan Free, Health Check Path `/healthz`.
Environment variables:
- `GOOGLE_API_KEY` = your key
- `GEMINI_MODEL` = `gemini-3.5-flash-lite`
- `EMBED_MODEL` = `models/gemini-embedding-001`

The build trains the models, so the first one takes several minutes. Open `https://YOUR-API.onrender.com/healthz`; it should show ok.

**Frontend**: New > Static Site > same repo. Root Directory `frontend`, Build Command `npm install && npm run build`, Publish Directory `dist`.
Environment variable: `VITE_API_URL` = your backend URL, no slash at the end.

**CORS**: in the backend add `FRONTEND_URL` = your static site URL, then redeploy the backend.
If you change `VITE_API_URL` later, redeploy the static site.

(`render.yaml` can create both at once with New > Blueprint.)

## 3. Check the live site
- Home shows revenue about 19.4 million and the country filter changes it.
- AI Assistant: the Workflow line should say FAISS. If it shows a red "Gemini" message, read the backend logs: usually a wrong key, quota or model name.
- Take `screenshots/assistant.png`, add it and the two live links to README.md.
- Free services sleep after 15 minutes idle and take about a minute to wake. Open the site a few minutes before your demo.
- If the backend restarts with an out-of-memory error: it uses about 400 MB of the 512 MB limit in testing. Remove "Random Forest" from `models()` in `train.py` and from the Ensemble to reduce it.

## 4. Submit
Three links: GitHub, live dashboard, LinkedIn post. LinkedIn draft:

> Small retailers often have sales data but no easy way to read it. We built StockPulse Lite: sales KPIs, a product performance report, next-month revenue forecasts and an AI assistant that shows its sources. Built with Python, scikit-learn, LangChain, LangGraph, FAISS, FastAPI, React and Render. On 3 unseen months our forecast error (MAE £170.71) beat the last-month baseline (£181.70). GitHub: <link> Live: <link>

## 5. Viva, in simple words
- **Cleaning:** remove rows that are not real sales.
- **Returns:** cancelled invoices are removed, so revenue is gross.
- **Lag features:** what the product earned 1, 2, 3 months ago.
- **Chronological split:** learn from the past, test on the future.
- **Validation vs test:** choose the model on validation; report on test.
- **MAE:** average mistake in pounds. **RMSE:** punishes big mistakes more. **R2:** share of variation explained.
- **Is the model much better?** No. It beats the naive baseline by about 6% on MAE, and its RMSE is slightly higher than the baseline's. Say this honestly.
- **Forecast range:** built from past errors; it covered about 72% of test cases, not the 80% aimed for.
- **ABC grades:** A = about 80% of revenue, B = 15%, C = 5%.
- **RAG:** find relevant text first, then answer from it. Numbers come from pandas tools, not from the language model.
- **LangGraph:** fixed steps: analytics, retrieve, check evidence, answer.
- **Practice change:** add a chart in `main.py` (one line in HOW, one in `chart`) and its name in `main.jsx`.
