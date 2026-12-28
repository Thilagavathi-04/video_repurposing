from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.models.contracts import (
    ApprovedConcept,
    EditingBlueprint,
    OpportunityCandidate,
    RenderedVideoArtifact,
    SourceKnowledgeModel,
    SourceManifest,
    SourceTimeline,
    VideoScript,
)


class VideoAnalyzerProvider(ABC):
    """Abstract interface for multimodal video understanding (e.g., TwelveLabs)."""

    @abstractmethod
    async def analyze_video(self, manifest: SourceManifest) -> SourceTimeline:
        raise NotImplementedError


class LLMReasoningProvider(ABC):
    """Abstract interface for LLM reasoning, KB extraction, and script generation (e.g., Gemini)."""

    @abstractmethod
    async def build_knowledge_model(self, timeline: SourceTimeline) -> SourceKnowledgeModel:
        raise NotImplementedError

    @abstractmethod
    async def discover_opportunities(
        self, kb: SourceKnowledgeModel, requested_count: int
    ) -> list[OpportunityCandidate]:
        raise NotImplementedError

    @abstractmethod
    async def generate_script(
        self, concept: ApprovedConcept, target_duration_seconds: int = 30
    ) -> VideoScript:
        raise NotImplementedError


class VideoGeneratorProvider(ABC):
    """Abstract interface for short-form video generation/rendering (e.g., Gemini Veo / FFmpeg)."""

    @abstractmethod
    async def render_video(
        self,
        job_id: str,
        concept: ApprovedConcept,
        script: VideoScript,
        blueprint: EditingBlueprint,
        output_path: Path,
        source_manifest: SourceManifest,
    ) -> RenderedVideoArtifact:
        raise NotImplementedError
