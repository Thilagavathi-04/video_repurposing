from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
import httpx

from app.config import Settings
from app.models.contracts import SourceManifest, SourceTimeline, TimelineSegment
from app.providers.base import VideoAnalyzerProvider
from app.providers.dry_run import DryRunTwelveLabsAnalyzer
from app.providers.gemini import GeminiReasoningProvider, _mask_key

logger = logging.getLogger(__name__)


class TwelveLabsVideoAnalyzer(VideoAnalyzerProvider):
    """TwelveLabs API v1.3 video understanding adapter with automatic dry-run support."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._dry_run = DryRunTwelveLabsAnalyzer()

    async def analyze_video(self, manifest: SourceManifest) -> SourceTimeline:
        if self.settings.dry_run:
            logger.info("Using DryRunTwelveLabsAnalyzer for %s", manifest.source_id)
            return await self._dry_run.analyze_video(manifest)
        if not self.settings.twelvelabs_api_key:
            raise RuntimeError("TWELVELABS_API_KEY is required when DRY_RUN=false")

        logger.info(
            "TwelveLabsVideoAnalyzer.analyze_video: using TWELVELABS_API_KEY (%s) at %s for %s",
            _mask_key(self.settings.twelvelabs_api_key),
            self.settings.twelvelabs_base_url,
            manifest.filename,
        )
        headers = {"x-api-key": self.settings.twelvelabs_api_key}
        base_url = self.settings.twelvelabs_base_url.rstrip("/")
        model_name = (
            "pegasus1.5"
            if self.settings.twelvelabs_model_name == "pegasus1.2"
            else self.settings.twelvelabs_model_name
        )

        async with httpx.AsyncClient(timeout=300.0) as client:
            # Step 1: Upload media directly as a TwelveLabs v1.3 Asset
            with open(manifest.file_path, "rb") as f:
                asset_resp = await client.post(
                    f"{base_url}/assets",
                    headers=headers,
                    data={"method": "direct"},
                    files={"file": (manifest.filename, f, "video/mp4")},
                )
                asset_resp.raise_for_status()
                asset_id = asset_resp.json()["_id"]

            logger.info(
                "TwelveLabsVideoAnalyzer: created asset %s for %s; polling readiness",
                asset_id,
                manifest.filename,
            )

            # Step 2: Poll asset until ready
            for _ in range(120):
                status_resp = await client.get(f"{base_url}/assets/{asset_id}", headers=headers)
                status_resp.raise_for_status()
                st = status_resp.json()
                if st.get("status") == "ready":
                    break
                if st.get("status") == "failed":
                    raise RuntimeError(f"TwelveLabs asset processing failed: {st}")
                await asyncio.sleep(3)

            # Step 3: Analyze asset via v1.3 /analyze with pegasus1.5
            gen_resp = await client.post(
                f"{base_url}/analyze",
                headers=headers,
                json={
                    "model_name": model_name,
                    "video": {"type": "asset_id", "asset_id": asset_id},
                    "prompt": (
                        "Return ONLY a JSON array of objects representing chronological video segments. "
                        "Each object must have: start_seconds (number), end_seconds (number), "
                        "speaker (string), transcript (string), visual_description (string), "
                        "scene_label (string), ocr_text (string)."
                    ),
                    "stream": False,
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
