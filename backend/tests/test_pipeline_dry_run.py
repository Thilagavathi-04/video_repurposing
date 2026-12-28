from __future__ import annotations

from pathlib import Path
import pytest

from app.models.contracts import JobStatus, VideoStatus
from app.pipeline.orchestrator import PipelineOrchestrator


@pytest.mark.asyncio
async def test_full_dry_run_pipeline_produces_n_videos(
    orchestrator: PipelineOrchestrator, tmp_path: Path
) -> None:
    src = tmp_path / "sample_talk.mp4"
    src.write_bytes(b"DRY_RUN_VIDEO")

    job = orchestrator.create_job(
        source_filename="sample_talk.mp4",
        file_path=src,
        requested_count=3,
    )
    assert job.status == JobStatus.RECEIVED

    completed = await orchestrator.run_job(job.job_id, target_duration_seconds=30)

    assert completed.status == JobStatus.COMPLETED
    assert completed.completed_count == 3
    assert completed.failed_count == 0
    assert completed.timeline is not None
    assert len(completed.timeline.segments) >= 6
    assert completed.knowledge_base is not None
    assert len(completed.knowledge_base.items) >= 8
    assert completed.uniqueness_report is not None
    assert completed.uniqueness_report.passed is True
    assert len(completed.outputs) == 3

    for out in completed.outputs:
        assert out.artifact.status == VideoStatus.QA_PASSED
        assert Path(out.artifact.file_path).exists()
        assert out.artifact.file_size_bytes > 0
        assert len(out.script.scenes) == 4
        assert len(out.script.source_citations) >= 1
        assert out.qa_report.overall_passed is True

    assert completed.evaluation is not None
    assert completed.evaluation.overall_score >= 0.7
