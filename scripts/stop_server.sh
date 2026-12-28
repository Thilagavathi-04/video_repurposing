#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${ROOT_DIR}/logs"

stop_pid_file() {
  local name="$1"
  local pid_file="${LOG_DIR}/${name}.pid"
  if [ -f "${pid_file}" ]; then
    local pid
    pid="$(cat "${pid_file}")"
    if kill -0 "${pid}" 2>/dev/null; then
      echo "Stopping ${name} (PID ${pid})..."
      kill "${pid}" || true
    fi
    rm -f "${pid_file}"
  else
    echo "${name} PID file not found."
  fi
}

stop_pid_file "backend"
stop_pid_file "frontend"
echo "Servers stopped."
