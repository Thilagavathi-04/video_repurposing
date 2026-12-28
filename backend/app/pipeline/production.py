from __future__ import annotations

import asyncio

from app.models.contracts import (
    ApprovedConcept,
    EditingBlueprint,
    RenderedVideoArtifact,
    SourceManifest,
    VideoScript,
)
from app.providers.base import LLMReasoningProvider, VideoGeneratorProvider
from app.storage.artifacts import ArtifactStore


EDITING_STYLE_BY_TYPE = {
    "Educational explainer": "Clear structure, diagrams, keyword emphasis, moderate pacing",
    "Opinion or debate": "Strong opening, speaker-focused cuts, emphasized quotations",
    "Storytelling": "Narrative progression, purposeful pauses, cinematic continuity",
    "Technical explanation": "Screen recordings, diagrams, labels, precise visual references",
    "Business insight": "Professional footage, restrained typography, clear takeaways",
    "Interview highlight": "Speaker framing, accurate subtitles, context-preserving cuts",
}


class VideoProductionLayer:
    """Layer 5: Independent per-video script, blueprint, and video rendering."""

    def __init__(
        self,
        reasoner: LLMReasoningProvider,
        generator: VideoGeneratorProvider,
        artifact_store: ArtifactStore,
        resolution: str = "540x960",
        aspect_ratio: str = "9:16",
        fps: int = 24,
        max_concurrent: int = 3,
    ) -> None:
        self.reasoner = reasoner
        self.generator = generator
        self.artifact_store = artifact_store
        self.resolution = resolution
        self.aspect_ratio = aspect_ratio
        self.fps = fps
        self.semaphore = asyncio.Semaphore(max_concurrent)

    def build_blueprint(self, concept: ApprovedConcept, script: VideoScript) -> EditingBlueprint:
        style = EDITING_STYLE_BY_TYPE.get(
            concept.video_type, "Clean short-form pacing with synced captions"
        )
        return EditingBlueprint(
            video_id=concept.video_id,
            video_type=concept.video_type,
            editing_style=style,
            aspect_ratio=self.aspect_ratio,
            resolution=self.resolution,
            fps=self.fps,
            scenes=script.scenes,
        )

    async def produce_single_video(
        self,
        job_id: str,
        concept: ApprovedConcept,
        source_manifest: SourceManifest,
        version: int = 1,
    ) -> tuple[VideoScript, EditingBlueprint, RenderedVideoArtifact]:
        async with self.semaphore:
            script = await self.reasoner.generate_script(
                concept, target_duration_seconds=concept.target_duration_seconds
            )
            blueprint = self.build_blueprint(concept, script)
            output_path = self.artifact_store.video_output_path(
                job_id, concept.video_id, version=version
            )
            artifact = await self.generator.render_video(
                job_id=job_id,
                concept=concept,
                script=script,
                blueprint=blueprint,
                output_path=output_path,
                source_manifest=source_manifest,
            )
            return script, blueprint, artifact
