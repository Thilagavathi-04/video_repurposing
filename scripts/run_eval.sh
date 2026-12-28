#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COUNT="${1:-4}"

echo "=== Running Portfolio Evaluation (Dry Run, N=${COUNT}) ==="
cd "${ROOT_DIR}/backend"
DRY_RUN=true \
CONFIG_PATH="${ROOT_DIR}/config/app.yaml" \
PROMPTS_PATH="${ROOT_DIR}/config/prompts.yaml" \
DATA_DIR="${ROOT_DIR}/data" \
ARTIFACT_DIR="${ROOT_DIR}/data/artifacts" \
UPLOAD_DIR="${ROOT_DIR}/data/uploads" \
SQLITE_DB_PATH="${ROOT_DIR}/data/repurposing.db" \
uv run python -c "
import asyncio, json
from app.config import get_settings
from app.pipeline.orchestrator import PipelineOrchestrator
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase

async def main():
    settings = get_settings()
    sample = settings.upload_dir / 'eval_benchmark_source.mp4'
    sample.write_bytes(b'DRY_RUN_EVAL_SOURCE')
    orch = PipelineOrchestrator(settings, JobDatabase(settings.sqlite_db_path), ArtifactStore(settings.artifact_dir))
    job = orch.create_job('eval_benchmark_source.mp4', sample, requested_count=${COUNT})
    res = await orch.run_job(job.job_id)
    print(json.dumps(res.evaluation.model_dump(), indent=2))

asyncio.run(main())
"
