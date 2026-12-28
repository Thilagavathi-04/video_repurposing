#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_PORT="${BACKEND_PORT:-8000}"
COUNT="${1:-3}"

if curl -sf "http://localhost:${BACKEND_PORT}/api/v1/health" >/dev/null 2>&1; then
  echo "Server is running. Populating sample job (N=${COUNT}) via API..."
  curl -sf -X POST "http://localhost:${BACKEND_PORT}/api/v1/jobs/populate-sample?requested_count=${COUNT}" | python3 -m json.tool
else
  echo "Server not running. Populating sample job (N=${COUNT}) directly via uv..."
  cd "${ROOT_DIR}/backend"
  DRY_RUN=true \
  CONFIG_PATH="${ROOT_DIR}/config/app.yaml" \
  PROMPTS_PATH="${ROOT_DIR}/config/prompts.yaml" \
  DATA_DIR="${ROOT_DIR}/data" \
  ARTIFACT_DIR="${ROOT_DIR}/data/artifacts" \
  UPLOAD_DIR="${ROOT_DIR}/data/uploads" \
  SQLITE_DB_PATH="${ROOT_DIR}/data/repurposing.db" \
  uv run python -c "
import asyncio
from pathlib import Path
from app.config import get_settings
from app.pipeline.orchestrator import PipelineOrchestrator
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase

async def main():
    settings = get_settings()
    sample = settings.upload_dir / 'ai_agents_in_production_keynote.mp4'
    sample.write_bytes(b'DRY_RUN_SAMPLE_VIDEO')
    orch = PipelineOrchestrator(settings, JobDatabase(settings.sqlite_db_path), ArtifactStore(settings.artifact_dir))
    job = orch.create_job('ai_agents_in_production_keynote.mp4', sample, requested_count=${COUNT})
    res = await orch.run_job(job.job_id)
    print(f'Populated job {res.job_id}: status={res.status.value}, outputs={len(res.outputs)}, eval_score={res.evaluation.overall_score}')

asyncio.run(main())
"
fi
