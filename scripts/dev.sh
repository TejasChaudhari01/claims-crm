#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d backend/.venv ]]; then
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements.txt
fi

if [[ ! -d frontend/node_modules ]]; then
  (cd frontend && npm install)
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

export PYTHONPATH="$ROOT/backend"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/claims_crm.db}"

backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 48216 --reload &
API_PID=$!
(cd frontend && npm run dev -- --host 127.0.0.1 --port 48217) &
WEB_PID=$!

cleanup() {
  kill "$API_PID" "$WEB_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "API  http://127.0.0.1:48216/docs"
echo "App  http://127.0.0.1:48217"
wait
