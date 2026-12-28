from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import Settings
from app.models.contracts import (
    ApprovedConcept,
    EditingBlueprint,
    OpportunityCandidate,
    RenderedVideoArtifact,
    SourceKnowledgeModel,
    SourceManifest,
    SourceTimeline,
    TimelineSegment,
    VideoScript,
    VideoStatus,
)
from app.providers.base import LLMReasoningProvider, VideoGeneratorProvider
from app.providers.dry_run import DryRunGeminiReasoner, DryRunVideoGenerator

logger = logging.getLogger(__name__)


def _mask_key(key: str) -> str:
    if len(key) <= 10:
        return "***" if key else "(unset)"
    return f"{key[:6]}...{key[-4:]}"


class _OpportunityList(BaseModel):
    candidates: list[OpportunityCandidate]


class _SegmentList(BaseModel):
    segments: list[TimelineSegment]
    global_summary: str = ""


class GeminiReasoningProvider(LLMReasoningProvider):
    """Google Gemini LLM reasoning adapter with dry-run fallback."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._dry_run = DryRunGeminiReasoner()

    def _client(self) -> genai.Client:
        return genai.Client(api_key=self.settings.gemini_api_key)

    async def build_knowledge_model(self, timeline: SourceTimeline) -> SourceKnowledgeModel:
        if self.settings.dry_run:
            logger.info("Using DryRunGeminiReasoner.build_knowledge_model")
            return await self._dry_run.build_knowledge_model(timeline)
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when DRY_RUN=false")

        logger.info(
            "GeminiReasoningProvider.build_knowledge_model: using GEMINI_API_KEY (%s) with model=%s",
            _mask_key(self.settings.gemini_api_key),
            self.settings.gemini_reasoning_model,
        )
        client = self._client()
        prompt = (
            "Extract a SourceKnowledgeModel JSON matching the schema from this timeline:\n"
            + timeline.model_dump_json()
        )
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.settings.gemini_reasoning_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SourceKnowledgeModel,
                temperature=0.3,
            ),
        )
        logger.info(
            "GeminiReasoningProvider.build_knowledge_model: received response (%d chars)",
            len(response.text or ""),
        )
        return SourceKnowledgeModel.model_validate_json(response.text)

    async def discover_opportunities(
        self, kb: SourceKnowledgeModel, requested_count: int
    ) -> list[OpportunityCandidate]:
        if self.settings.dry_run:
            logger.info("Using DryRunGeminiReasoner.discover_opportunities")
            return await self._dry_run.discover_opportunities(kb, requested_count)
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when DRY_RUN=false")

        logger.info(
            "GeminiReasoningProvider.discover_opportunities: using GEMINI_API_KEY (%s) with model=%s (requested_count=%d)",
            _mask_key(self.settings.gemini_api_key),
            self.settings.gemini_reasoning_model,
            requested_count,
        )
        client = self._client()
        prompt = (
            f"Identify {requested_count + 2} distinct short-form video opportunities "
            f"from this SourceKnowledgeModel:\n{kb.model_dump_json()}"
        )
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.settings.gemini_reasoning_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=_OpportunityList,
                temperature=0.5,
            ),
        )
        parsed = _OpportunityList.model_validate_json(response.text)
        logger.info(
            "GeminiReasoningProvider.discover_opportunities: returned %d candidates",
            len(parsed.candidates),
        )
        return parsed.candidates

    async def generate_script(
        self, concept: ApprovedConcept, target_duration_seconds: int = 30
    ) -> VideoScript:
        if self.settings.dry_run:
            logger.info("Using DryRunGeminiReasoner.generate_script for %s", concept.video_id)
            return await self._dry_run.generate_script(concept, target_duration_seconds)
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when DRY_RUN=false")

        logger.info(
            "GeminiReasoningProvider.generate_script: using GEMINI_API_KEY (%s) with model=%s for %s",
            _mask_key(self.settings.gemini_api_key),
            self.settings.gemini_reasoning_model,
            concept.video_id,
        )
        client = self._client()
        prompt = (
            f"Write a {target_duration_seconds}-second VideoScript JSON grounded strictly in:\n"
            + concept.model_dump_json()
        )
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.settings.gemini_reasoning_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=VideoScript,
                temperature=0.7,
            ),
        )
        logger.info(
            "GeminiReasoningProvider.generate_script: generated script for %s (%d chars)",
            concept.video_id,
            len(response.text or ""),
        )
        return VideoScript.model_validate_json(response.text)

    async def analyze_video_timeline(self, manifest: SourceManifest) -> SourceTimeline:
        """Fallback multimodal video understanding using Gemini Files API."""
        logger.info(
            "GeminiReasoningProvider.analyze_video_timeline: using GEMINI_API_KEY (%s) with model=%s for %s",
            _mask_key(self.settings.gemini_api_key),
            self.settings.gemini_reasoning_model,
            manifest.filename,
        )
        client = self._client()
        uploaded = await asyncio.to_thread(client.files.upload, file=manifest.file_path)
        for _ in range(30):
            state = getattr(getattr(uploaded, "state", None), "name", None) or str(
                getattr(uploaded, "state", "")
            )
            if "ACTIVE" in state.upper():
                break
            if "FAILED" in state.upper():
                raise RuntimeError(f"Gemini file processing failed: {state}")
            await asyncio.sleep(2)
            uploaded = await asyncio.to_thread(client.files.get, name=uploaded.name)

        prompt = (
            f"Analyze this video (source_id={manifest.source_id}, duration={manifest.duration_seconds:.1f}s) "
            "and extract chronological TimelineSegment entries covering speech, visual descriptions, "
            "scene labels, and any on-screen OCR text, plus a concise global_summary."
        )
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=self.settings.gemini_reasoning_model,
            contents=[uploaded, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=_SegmentList,
                temperature=0.2,
            ),
        )
        parsed = _SegmentList.model_validate_json(response.text)
        segments = parsed.segments
        for idx, seg in enumerate(segments, start=1):
            seg.source_id = manifest.source_id
            if not seg.segment_id:
                seg.segment_id = f"{manifest.source_id}-SEG-{idx:03d}"
        logger.info(
            "GeminiReasoningProvider.analyze_video_timeline: extracted %d segments for %s",
            len(segments),
            manifest.filename,
        )
        return SourceTimeline(
            source_id=manifest.source_id,
            duration_seconds=manifest.duration_seconds or 60.0,
            segments=segments,
            global_summary=parsed.global_summary,
            provider="gemini_multimodal",
        )


class GeminiVideoGenerator(VideoGeneratorProvider):
    """Google Gemini Veo video generation adapter with FFmpeg clip fallback."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._dry_run = DryRunVideoGenerator()

    async def render_video(
        self,
        job_id: str,
        concept: ApprovedConcept,
        script: VideoScript,
        blueprint: EditingBlueprint,
        output_path: Path,
        source_manifest: SourceManifest,
    ) -> RenderedVideoArtifact:
        if self.settings.dry_run:
            logger.info("Using DryRunVideoGenerator for %s", concept.video_id)
            return await self._dry_run.render_video(
                job_id, concept, script, blueprint, output_path, source_manifest
            )
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when DRY_RUN=false")

        try:
            logger.info(
                "GeminiVideoGenerator.render_video: using GEMINI_API_KEY (%s) with model=%s for %s",
                _mask_key(self.settings.gemini_api_key),
                self.settings.gemini_video_model,
                concept.video_id,
            )
            client = genai.Client(api_key=self.settings.gemini_api_key)
            prompt = (
                f"Create a {concept.target_duration_seconds}s {blueprint.aspect_ratio} "
                f"short-form video ({blueprint.editing_style}). Narration: {script.full_narration}"
            )
            operation = await asyncio.to_thread(
                client.models.generate_videos,
                model=self.settings.gemini_video_model,
                prompt=prompt,
            )
            for _ in range(36):
                if operation.done:
                    break
                await asyncio.sleep(5)
                operation = await asyncio.to_thread(client.operations.get, operation)

            generated = operation.result
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if generated and getattr(generated, "generated_videos", None):
                video_obj = generated.generated_videos[0]
                await asyncio.to_thread(client.files.download, file=video_obj.video)
                video_obj.video.save(str(output_path))

            if output_path.exists() and output_path.stat().st_size > 0:
                return RenderedVideoArtifact(
                    video_id=concept.video_id,
                    status=VideoStatus.QA_PASSED,
                    file_path=str(output_path),
                    media_url=f"/api/v1/media/{job_id}/videos/{output_path.name}",
                    duration_seconds=float(concept.target_duration_seconds),
                    file_size_bytes=output_path.stat().st_size,
                    resolution=blueprint.resolution,
                    provider="gemini_veo",
                    version=1,
                )
        except Exception as exc:
            logger.warning("Gemini Veo generation failed (%s); falling back to FFmpeg source clip.", exc)

        return await self._dry_run.render_video(
            job_id, concept, script, blueprint, output_path, source_manifest
        )
