#!/bin/bash
# Website + API together on port 8000, visible to your network
cd "$(dirname "$0")/backend" && . ../.venv/bin/activate && exec uvicorn main:app --host 0.0.0.0 --port 8000
