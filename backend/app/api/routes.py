from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.models.api import CreateJobRequest, JobSummaryResponse, SampleVideoInfo
from app.models.contracts import JobRecord
from app.pipeline.orchestrator import PipelineOrchestrator
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase

router = APIRouter(prefix="/api/v1", tags=["repurposing"])

SAMPLE_CATALOG: list[SampleVideoInfo] = [
    SampleVideoInfo(
        sample_id="ai-agents-prod",
        filename="ai_agents_in_production_keynote.mp4",
        title="AI Agents in Production: Reliability, Sandboxing & Eval",
        duration_seconds=700.0,
        description=(
            "12-minute engineering keynote with Dr. Elena Vance and Marcus Chen covering "
            "tool sandboxing, deterministic orchestration, tiered model routing, and provenance."
        ),
        file_exists=True,
    ),
    SampleVideoInfo(
        sample_id="multimodal-pipeline",
        filename="multimodal_video_architecture_deepdive.mp4",
        title="Multimodal Video Understanding & Portfolio Planning",
        duration_seconds=540.0,
        description=(
            "Architecture walkthrough on aligning speech, OCR, and visual scenes for "
            "short-form content repurposing."
        ),
        file_exists=True,
    ),
]


def get_db(settings: Annotated[Settings, Depends(get_settings)]) -> JobDatabase:
    return JobDatabase(settings.sqlite_db_path)


def get_artifacts(settings: Annotated[Settings, Depends(get_settings)]) -> ArtifactStore:
    return ArtifactStore(settings.artifact_dir)


def get_orchestrator(
    settings: Annotated[Settings, Depends(get_settings)],
    db: Annotated[JobDatabase, Depends(get_db)],
    artifacts: Annotated[ArtifactStore, Depends(get_artifacts)],
) -> PipelineOrchestrator:
    return PipelineOrchestrator(settings=settings, db=db, artifact_store=artifacts)


@router.get("/health")
async def health_check(settings: Annotated[Settings, Depends(get_settings)]) -> dict:
    return {
        "status": "ok",
        "dry_run": settings.dry_run,
        "env": settings.app_env,
        "providers": {
            "video_analysis": "dry_run_twelvelabs" if settings.dry_run else "twelvelabs",
            "llm_reasoning": "dry_run_gemini" if settings.dry_run else "gemini",
            "video_generation": "dry_run_ffmpeg" if settings.dry_run else "gemini_veo",
        },
    }


@router.get("/samples", response_model=list[SampleVideoInfo])
async def list_samples(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[SampleVideoInfo]:
    if not settings.dry_run:
        return []
    return SAMPLE_CATALOG


async def _run_job_background(
    orchestrator: PipelineOrchestrator,
    job_id: str,
    target_duration_seconds: int,
) -> None:
    try:
        await orchestrator.run_job(job_id, target_duration_seconds=target_duration_seconds)
    except Exception:
        # PipelineOrchestrator.run_job already logs and persists JobStatus.FAILED + error_message
        pass


@router.post("/jobs", response_model=JobRecord)
async def create_and_run_job(
    request: CreateJobRequest,
    background_tasks: BackgroundTasks,
    orchestrator: Annotated[PipelineOrchestrator, Depends(get_orchestrator)],
    settings: Annotated[Settings, Depends(get_settings)],
    background: bool = False,
) -> JobRecord:
    source_path = settings.upload_dir / request.source_filename
    if settings.dry_run:
        if not source_path.exists():
            source_path.parent.mkdir(parents=True, exist_ok=True)
            source_path.write_bytes(b"DRY_RUN_SOURCE_VIDEO_PLACEHOLDER")
    elif not source_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"Source file '{request.source_filename}' not found. Upload a real video.",
        )

    job = orchestrator.create_job(
        source_filename=request.source_filename,
        file_path=source_path,
        requested_count=request.requested_count,
    )
    if background:
        background_tasks.add_task(
            _run_job_background, orchestrator, job.job_id, request.target_duration_seconds
        )
        return job
    return await orchestrator.run_job(
        job.job_id, target_duration_seconds=request.target_duration_seconds
    )


@router.post("/jobs/upload", response_model=JobRecord)
async def upload_and_run_job(
    background_tasks: BackgroundTasks,
    orchestrator: Annotated[PipelineOrchestrator, Depends(get_orchestrator)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    requested_count: int = Form(3),
    target_duration_seconds: int = Form(30),
    background: bool = False,
) -> JobRecord:
    filename = file.filename or "uploaded_video.mp4"
    dest = settings.upload_dir / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = await file.read()
    dest.write_bytes(content)

    job = orchestrator.create_job(
        source_filename=filename,
        file_path=dest,
        requested_count=requested_count,
    )
    if background:
        background_tasks.add_task(
            _run_job_background, orchestrator, job.job_id, target_duration_seconds
        )
        return job
    return await orchestrator.run_job(
        job.job_id, target_duration_seconds=target_duration_seconds
    )


@router.post("/jobs/populate-sample", response_model=JobRecord)
async def populate_sample_job(
    orchestrator: Annotated[PipelineOrchestrator, Depends(get_orchestrator)],
    settings: Annotated[Settings, Depends(get_settings)],
    requested_count: int = 3,
) -> JobRecord:
    if not settings.dry_run:
        raise HTTPException(
            status_code=400,
            detail="Sample dummy data is disabled when DRY_RUN=false. Please upload a real video.",
        )
    sample = SAMPLE_CATALOG[0]
    sample_path = settings.upload_dir / sample.filename
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    if not sample_path.exists():
        sample_path.write_bytes(b"DRY_RUN_SAMPLE_VIDEO_CONTENT")
    job = orchestrator.create_job(
        source_filename=sample.filename,
        file_path=sample_path,
        requested_count=requested_count,
    )
    return await orchestrator.run_job(job.job_id, target_duration_seconds=30)


@router.get("/jobs", response_model=list[JobSummaryResponse])
async def list_jobs(db: Annotated[JobDatabase, Depends(get_db)]) -> list[JobSummaryResponse]:
    jobs = db.list_jobs()
    return [
        JobSummaryResponse(
            job_id=j.job_id,
            status=j.status.value,
            requested_count=j.requested_count,
            completed_count=j.completed_count,
            failed_count=j.failed_count,
            dry_run=j.dry_run,
            source_filename=j.source_manifest.filename if j.source_manifest else None,
            created_at=j.created_at.isoformat(),
            updated_at=j.updated_at.isoformat(),
        )
        for j in jobs
    ]


@router.get("/jobs/{job_id}", response_model=JobRecord)
async def get_job(job_id: str, db: Annotated[JobDatabase, Depends(get_db)]) -> JobRecord:
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return job


@router.get("/media/{job_id}/videos/{filename}")
async def serve_video_artifact(
    job_id: str,
    filename: str,
    artifacts: Annotated[ArtifactStore, Depends(get_artifacts)],
) -> FileResponse:
    video_path = artifacts.videos_dir(job_id) / filename
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video artifact not found")
    return FileResponse(path=str(video_path), media_type="video/mp4", filename=filename)
