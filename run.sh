#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "==> Brasswork Makerspace: Starting Offline Pipeline + Backend + Frontend"

# 1. Ensure offline pipeline outputs exist
if [ ! -f "output/drafts.jsonl" ] || [ ! -f "output/rule_checks.csv" ]; then
  echo "==> Generating initial offline pipeline outputs..."
  python scripts/run_pipeline.py --input data --output output --offline
fi

# 2. Install frontend dependencies if missing
if [ ! -d "frontend/node_modules" ]; then
  echo "==> Installing frontend dependencies..."
  (cd frontend && npm install)
fi

cleanup() {
  echo ""
  echo "==> Shutting down Brasswork services..."
  kill "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
  wait "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

# 3. Start FastAPI backend
echo "==> Starting FastAPI backend on http://localhost:8000 (Swagger: http://localhost:8000/docs)"
(cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000) &
BACKEND_PID=$!

# 4. Start Next.js frontend
echo "==> Starting Next.js frontend on http://localhost:3000"
(cd frontend && npm run dev) &
FRONTEND_PID=$!

echo "==> Brasswork is running. Press Ctrl+C to stop."
wait "$BACKEND_PID" "$FRONTEND_PID"
