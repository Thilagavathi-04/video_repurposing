from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.routes import get_artifacts, get_db, get_orchestrator
from app.config import Settings, get_settings
from app.main import app
from app.pipeline.orchestrator import PipelineOrchestrator
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase


def test_api_health_samples_and_populate_sample(dry_settings: Settings) -> None:
    db = JobDatabase(dry_settings.sqlite_db_path)
    artifacts = ArtifactStore(dry_settings.artifact_dir)
    orch = PipelineOrchestrator(settings=dry_settings, db=db, artifact_store=artifacts)

    app.dependency_overrides[get_settings] = lambda: dry_settings
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_artifacts] = lambda: artifacts
    app.dependency_overrides[get_orchestrator] = lambda: orch

    try:
        client = TestClient(app)

        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["dry_run"] is True

        samples = client.get("/api/v1/samples")
        assert samples.status_code == 200
        assert len(samples.json()) >= 2

        pop = client.post("/api/v1/jobs/populate-sample?requested_count=3")
        assert pop.status_code == 200
        job_data = pop.json()
        assert job_data["status"] == "completed"
        assert len(job_data["outputs"]) == 3

        media_url = job_data["outputs"][0]["artifact"]["media_url"]
        media_resp = client.get(media_url)
        assert media_resp.status_code == 200
        assert media_resp.headers["content-type"] == "video/mp4"
    finally:
        app.dependency_overrides.clear()
