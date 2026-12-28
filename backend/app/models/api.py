from __future__ import annotations

from pydantic import BaseModel, Field


class CreateJobRequest(BaseModel):
    source_filename: str = Field(..., description="Filename or sample identifier")
    requested_count: int = Field(default=3, ge=1, le=12, description="Target N short-form videos")
    target_duration_seconds: int = Field(default=30, ge=15, le=60)
    aspect_ratio: str = Field(default="9:16")
    use_sample: bool = Field(default=False)


class JobSummaryResponse(BaseModel):
    job_id: str
    status: str
    requested_count: int
    completed_count: int
    failed_count: int
    dry_run: bool
    source_filename: str | None = None
    created_at: str
    updated_at: str


class SampleVideoInfo(BaseModel):
    sample_id: str
    filename: str
    title: str
    duration_seconds: float
    description: str
    file_exists: bool
