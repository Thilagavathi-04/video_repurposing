from __future__ import annotations

from pathlib import Path
from pydantic import BaseModel


class ArtifactStore:
    """Versioned checkpoint and media artifact store per job."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def job_dir(self, job_id: str) -> Path:
        path = self.base_dir / job_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def videos_dir(self, job_id: str) -> Path:
        path = self.job_dir(job_id) / "videos"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_json_artifact(self, job_id: str, name: str, model: BaseModel) -> Path:
        target = self.job_dir(job_id) / f"{name}.json"
        target.write_text(model.model_dump_json(indent=2), encoding="utf-8")
        return target

    def video_output_path(self, job_id: str, video_id: str, version: int = 1) -> Path:
        return self.videos_dir(job_id) / f"{video_id}_v{version}.mp4"
