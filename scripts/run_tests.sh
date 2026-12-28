#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=== Running Backend Dry-Run Tests (uv + pytest) ==="
cd "${ROOT_DIR}/backend"
DRY_RUN=true uv run pytest -v

echo "=== Building React Frontend (TypeScript + Vite) ==="
cd "${ROOT_DIR}/frontend"
npm run build

echo "=== All checks passed! ==="
