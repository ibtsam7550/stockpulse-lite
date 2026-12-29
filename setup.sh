#!/bin/bash
# Run once: ./setup.sh
set -e; cd "$(dirname "$0")"
sudo apt update && sudo apt install -y python3-venv python3-pip nodejs npm curl
python3 -m venv .venv && . .venv/bin/activate && pip install -r backend/requirements.txt
[ -f backend/.env ] || cp backend/.env.example backend/.env
(cd backend && python prep.py && MPLBACKEND=Agg python eda.py && python train.py && python clf.py)
(cd frontend && npm install && npm run build)
echo "Done. Add your key in backend/.env, then run ./run.sh or ./share.sh"
