#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${ROOT_DIR}/logs"
mkdir -p "${LOG_DIR}"

if [ -f "${ROOT_DIR}/.env" ]; then
  set -a
  source "${ROOT_DIR}/.env"
  set +a
elif [ -f "${ROOT_DIR}/.env.dryrun" ]; then
  set -a
  source "${ROOT_DIR}/.env.dryrun"
  set +a
fi

export DRY_RUN="${DRY_RUN:-true}"
export CONFIG_PATH="${ROOT_DIR}/config/app.yaml"
export PROMPTS_PATH="${ROOT_DIR}/config/prompts.yaml"
export DATA_DIR="${ROOT_DIR}/data"
export ARTIFACT_DIR="${ROOT_DIR}/data/artifacts"
export UPLOAD_DIR="${ROOT_DIR}/data/uploads"
export SQLITE_DB_PATH="${ROOT_DIR}/data/repurposing.db"

echo "Starting Backend (DRY_RUN=${DRY_RUN}) with uv..."
(
  cd "${ROOT_DIR}/backend"
  nohup uv run uvicorn app.main:app --host "${BACKEND_HOST:-0.0.0.0}" --port "${BACKEND_PORT:-8000}" \
    > "${LOG_DIR}/backend.log" 2>&1 &
  echo $! > "${LOG_DIR}/backend.pid"
)

echo "Starting Frontend (Vite)..."
(
  cd "${ROOT_DIR}/frontend"
  nohup npm run dev -- --host 0.0.0.0 --port "${FRONTEND_PORT:-5173}" \
    > "${LOG_DIR}/frontend.log" 2>&1 &
  echo $! > "${LOG_DIR}/frontend.pid"
)

echo "Backend PID:  $(cat "${LOG_DIR}/backend.pid") -> http://localhost:${BACKEND_PORT:-8000}/docs"
echo "Frontend PID: $(cat "${LOG_DIR}/frontend.pid") -> http://localhost:${FRONTEND_PORT:-5173}"
