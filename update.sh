#!/bin/bash
# Keeps your key and data; rebuilds everything, tests it and writes the report
set -e; cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate && pip install -q -r backend/requirements.txt -r requirements-dev.txt
[ -f backend/.env ] || cp backend/.env.example backend/.env
sed -i 's/^GEMINI_MODEL=.*/GEMINI_MODEL=gemini-3.5-flash-lite/' backend/.env
(cd backend && python fetch.py && python prep.py && MPLBACKEND=Agg python eda.py && python train.py && python clf.py && python report.py)
jupyter nbconvert --to notebook --execute --inplace notebooks/eda.ipynb
(cd backend && python -m pytest -q ../tests)
(cd frontend && npm install && npm run build)
echo "ALL DONE. Run ./run.sh"
