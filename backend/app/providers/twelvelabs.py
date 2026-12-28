from __future__ import annotations

import asyncio
import json
import logging
import httpx

from app.config import Settings
from app.models.contracts import SourceManifest, SourceTimeline, TimelineSegment
from app.providers.base import VideoAnalyzerProvider
from app.providers.dry_run import DryRunTwelveLabsAnalyzer

logger = logging.getLogger(__name__)


class TwelveLabsVideoAnalyzer(VideoAnalyzerProvider):
    """TwelveLabs API v1.3 video understanding adapter with automatic dry-run support."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._dry_run = DryRunTwelveLabsAnalyzer()

    async def analyze_video(self, manifest: SourceManifest) -> SourceTimeline:
        if self.settings.dry_run or not self.settings.twelvelabs_api_key:
            logger.info("Using DryRunTwelveLabsAnalyzer for %s", manifest.source_id)
            return await self._dry_run.analyze_video(manifest)

        headers = {"x-api-key": self.settings.twelvelabs_api_key}
        base_url = self.settings.twelvelabs_base_url.rstrip("/")

        async with httpx.AsyncClient(timeout=180.0) as client:
            index_id = self.settings.twelvelabs_index_id
            if not index_id:
                resp = await client.post(
                    f"{base_url}/indexes",
                    headers=headers,
                    json={
                        "index_name": f"repurposing-{manifest.source_id}",
                        "models": [
                            {
                                "model_name": self.settings.twelvelabs_model_name,
                                "model_options": ["visual", "audio"],
                            }
                        ],
                    },
                )
                resp.raise_for_status()
                index_id = resp.json()["_id"]

            # Upload video indexing task
            with open(manifest.file_path, "rb") as f:
                task_resp = await client.post(
                    f"{base_url}/tasks",
                    headers=headers,
                    data={"index_id": index_id},
                    files={"video_file": (manifest.filename, f, "video/mp4")},
                )
                task_resp.raise_for_status()
                task_data = task_resp.json()
                task_id = task_data["_id"]
                video_id = task_data.get("video_id")

            # Poll task until indexing is ready
            for _ in range(60):
                status_resp = await client.get(f"{base_url}/tasks/{task_id}", headers=headers)
                status_resp.raise_for_status()
                st = status_resp.json()
                video_id = st.get("video_id", video_id)
                if st.get("status") == "ready":
                    break
                if st.get("status") == "failed":
                    raise RuntimeError(f"TwelveLabs indexing failed: {st}")
                await asyncio.sleep(5)

            # Request structured timestamped segments via /generate
            gen_resp = await client.post(
                f"{base_url}/generate",
                headers=headers,
                json={
                    "video_id": video_id,
                    "prompt": (
                        "Return ONLY a JSON array of objects representing chronological video segments. "
                        "Each object must have: start_seconds (number), end_seconds (number), "
                        "speaker (string), transcript (string), visual_description (string), "
                        "scene_label (string), ocr_text (string)."
                    ),
                },
            )
            gen_resp.raise_for_status()
            raw_text = gen_resp.json().get("data", "")

        segments: list[TimelineSegment] = []
        try:
            cleaned = raw_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                for idx, item in enumerate(parsed, start=1):
                    segments.append(
                        TimelineSegment(
                            segment_id=f"{manifest.source_id}-SEG-{idx:03d}",
                            source_id=manifest.source_id,
                            start_seconds=float(item.get("start_seconds", 0.0)),
                            end_seconds=float(item.get("end_seconds", manifest.duration_seconds or 30.0)),
                            speaker=str(item.get("speaker", "Speaker")),
                            transcript=str(item.get("transcript", "")),
                            visual_description=str(item.get("visual_description", "")),
                            scene_label=str(item.get("scene_label", f"Segment {idx}")),
                            ocr_text=str(item.get("ocr_text", "")),
                            confidence=0.9,
                        )
                    )
        except Exception:
            pass

        if not segments:
            segments.append(
                TimelineSegment(
                    segment_id=f"{manifest.source_id}-SEG-001",
                    source_id=manifest.source_id,
                    start_seconds=0.0,
                    end_seconds=manifest.duration_seconds or 60.0,
                    speaker="Speaker",
                    transcript=raw_text,
                    visual_description="Extracted via TwelveLabs Pegasus",
                    confidence=0.9,
                )
            )

        return SourceTimeline(
            source_id=manifest.source_id,
            duration_seconds=manifest.duration_seconds or 60.0,
            segments=segments,
            global_summary=raw_text[:500],
            provider="twelvelabs",
        )
