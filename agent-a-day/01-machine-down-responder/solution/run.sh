#!/usr/bin/env bash
# Start the Machine-Down Responder: backend (port 8000) + alarm board UI (port 5173).
# Usage: ./run.sh      Stop: Ctrl+C (stops both).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="$HERE/../../../course/.venv/bin/python"   # trainer's Python env with every backend package

if [ ! -f "$HERE/backend/.env" ]; then
  echo "Missing backend/.env. Add OPENROUTER_API_KEY=... and MODEL=qwen/qwen3.7-flash first."; exit 1
fi
if [ ! -x "$PY" ]; then
  echo "Python env not found at $PY. Run 'uv sync' in course/ first."; exit 1
fi
if [ ! -d "$HERE/ui/node_modules" ]; then
  (cd "$HERE/ui" && npm install)
fi

# Stop both servers when this script exits (Ctrl+C).
trap 'kill 0' EXIT

(cd "$HERE/backend" && "$PY" -m uvicorn api:app --port 8000) &
(cd "$HERE/ui" && npm run dev -- --port 5173 --strictPort) &

sleep 3
echo ""
echo "Alarm board: http://localhost:5173   API docs: http://localhost:8000/docs   (Ctrl+C to stop)"
[ -z "$NO_OPEN" ] && open http://localhost:5173 2>/dev/null || true
wait
