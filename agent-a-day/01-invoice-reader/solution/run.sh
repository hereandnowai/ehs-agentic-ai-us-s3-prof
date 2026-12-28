#!/usr/bin/env bash
# Start the Invoice Assistant: backend (port 8000) + UI (port 5173).
# Usage: ./run.sh      Stop: Ctrl+C (stops both).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"

if [ ! -f "$HERE/backend/.env" ]; then
  echo "Missing backend/.env. Add OPENROUTER_API_KEY=... and MODEL=openai/gpt-6-luna first."; exit 1
fi
if [ ! -d "$HERE/ui/node_modules" ]; then
  (cd "$HERE/ui" && npm install)
fi

# Stop both servers when this script exits (Ctrl+C).
trap 'kill 0' EXIT

(cd "$HERE/backend" && uv run uvicorn api:app --port 8000) &
(cd "$HERE/ui" && npm run dev -- --port 5173 --strictPort) &

sleep 4
echo ""
echo "Invoice Assistant: http://localhost:5173   API docs: http://localhost:8000/docs   (Ctrl+C to stop)"
[ -z "$NO_OPEN" ] && open http://localhost:5173 2>/dev/null || true
wait
