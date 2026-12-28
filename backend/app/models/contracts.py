from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# =============================================================================
# Job & Video Lifecycle States (Section 8.3 & 9)
# =============================================================================


class JobStatus(str, Enum):
    RECEIVED = "received"
    INGESTING = "ingesting"
    UNDERSTANDING = "understanding"
    PLANNING = "planning"
    UNIQUENESS_VALIDATION = "uniqueness_validation"
    PRODUCTION = "production"
    QUALITY_CHECK = "quality_check"
    COMPLETED = "completed"
    PARTIAL_COMPLETED = "partial_completed"
    FAILED = "failed"


class VideoStatus(str, Enum):
    CONCEPT_APPROVED = "concept_approved"
    SCRIPT_READY = "script_ready"
    VISUAL_PLAN_READY = "visual_plan_ready"
    RENDERING = "rendering"
    QA_PASSED = "qa_passed"
    QA_FAILED = "qa_failed"
    REPAIRING = "repairing"


# =============================================================================
# Layer 1: Input & Source Understanding Contracts (Section 3.2, 12)
# =============================================================================


class SourceManifest(BaseModel):
    source_id: str
    filename: str
    file_path: str
    modality: Literal["video", "audio", "document"] = "video"
    duration_seconds: float = 0.0
    width: int = 1920
    height: int = 1080
    size_bytes: int = 0
    provider_index_id: str | None = None
    provider_video_id: str | None = None


class TimelineSegment(BaseModel):
    segment_id: str
    source_id: str
    start_seconds: float
    end_seconds: float
    speaker: str = "Unknown"
    transcript: str
    visual_description: str = ""
    scene_label: str = ""
    ocr_text: str = ""
    confidence: float = 0.9


class SourceTimeline(BaseModel):
    source_id: str
    duration_seconds: float
    segments: list[TimelineSegment] = Field(default_factory=list)
    global_summary: str = ""
    provider: str = "dry_run"


# =============================================================================
# Layer 2: Content Intelligence / Knowledge Base Contracts (Section 3.3, 12)
# =============================================================================


class KnowledgeItemType(str, Enum):
    FACT = "fact"
    CLAIM = "claim"
    OPINION = "opinion"
    INSIGHT = "insight"
    EXAMPLE = "example"
    DECISION = "decision"


class KnowledgeItem(BaseModel):
    item_id: str
    item_type: KnowledgeItemType
    content: str
    speaker: str = "Unknown"
    source_id: str
    segment_id: str
    start_seconds: float
    end_seconds: float
    topic: str
    subtopic: str = ""
    is_synthesized: bool = False
    confidence: float = 0.9
    supporting_context: str = ""


class TopicNode(BaseModel):
    topic_id: str
    name: str
    parent_topic: str | None = None
    subtopics: list[str] = Field(default_factory=list)
    description: str = ""


class TopicRelationship(BaseModel):
    source_topic: str
    relation: Literal["supports", "contradicts", "exemplifies", "causes", "follows_from", "part_of"]
    target_topic: str


class SpeakerProfile(BaseModel):
    speaker_id: str
    name: str
    role_or_stance: str = ""
    key_themes: list[str] = Field(default_factory=list)
    attributed_item_ids: list[str] = Field(default_factory=list)


class SourceKnowledgeModel(BaseModel):
    source_id: str
    topics: list[TopicNode] = Field(default_factory=list)
    relationships: list[TopicRelationship] = Field(default_factory=list)
    speakers: list[SpeakerProfile] = Field(default_factory=list)
    items: list[KnowledgeItem] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=utc_now)


# =============================================================================
# Layer 3 & 4: Content Planning & Uniqueness Validation (Section 4, 5, 12.1)
# =============================================================================


class SourceEvidenceRef(BaseModel):
    source_id: str
    segment_id: str
    start_seconds: float
    end_seconds: float
    item_id: str
    quote_or_claim: str
    speaker: str = "Unknown"
    confidence: float = 0.9


class OpportunityCandidate(BaseModel):
    candidate_id: str
    topic: str
    subtopic: str = ""
    pov: str
    narrative_angle: str
    core_message: str
    target_audience: str = "General"
    richness_score: float = 0.8
    distinctiveness_score: float = 0.8
    evidence_strength: float = 0.8
    completeness_score: float = 0.8
    relevance_score: float = 0.8
    overall_score: float = 0.8
    source_evidence: list[SourceEvidenceRef] = Field(default_factory=list)


class UniquenessDecision(str, Enum):
    ACCEPT = "accept"
    REVISE = "revise"
    REPLACE = "replace"
    INSUFFICIENT_SOURCE = "insufficient_source"


class PairwiseOverlapResult(BaseModel):
    video_a_id: str
    video_b_id: str
    topic_overlap: float
    semantic_overlap: float
    narrative_overlap: float
    information_overlap: float
    pov_overlap: float
    audience_value_overlap: float
    source_overlap: float
    marginal_info_value: float
    decision: UniquenessDecision
    reason: str = ""


class ApprovedConcept(BaseModel):
    video_id: str
    title: str
    topic: str
    subtopic: str = ""
    pov: str
    narrative: str
    core_message: str
    target_duration_seconds: int = 30
    video_type: str = "Educational explainer"
    source_evidence: list[SourceEvidenceRef] = Field(default_factory=list)
    uniqueness_status: Literal["approved", "revised", "rejected"] = "approved"
    portfolio_score: float = 0.85


class UniquenessValidationReport(BaseModel):
    passed: bool
    requested_count: int
    approved_count: int
    retries_used: int = 0
    pairwise_checks: list[PairwiseOverlapResult] = Field(default_factory=list)
    rejected_candidates: list[dict[str, str]] = Field(default_factory=list)
    insufficiency_note: str | None = None


# =============================================================================
# Layer 5: Video Production Contracts (Section 6, 12)
# =============================================================================


class ScenePlan(BaseModel):
    scene_number: int
    purpose: Literal["hook", "context", "main_insight", "closing_takeaway"]
    start_seconds: float
    end_seconds: float
    narration_text: str
    visual_requirement: str
    source_footage_ref: str | None = None
    caption_text: str = ""
    transition: str = "cut"


class VideoScript(BaseModel):
    video_id: str
    title: str
    hook: str
    context: str
    main_insight: str
    closing_takeaway: str
    full_narration: str
    word_count: int
    estimated_duration_seconds: float
    scenes: list[ScenePlan] = Field(default_factory=list)
    source_citations: list[SourceEvidenceRef] = Field(default_factory=list)


class EditingBlueprint(BaseModel):
    video_id: str
    video_type: str
    editing_style: str
    aspect_ratio: str = "9:16"
    resolution: str = "540x960"
    fps: int = 24
    music_mood: str = "subtle_ambient"
    caption_style: str = "bold_bottom_safe"
    scenes: list[ScenePlan] = Field(default_factory=list)


class RenderedVideoArtifact(BaseModel):
    video_id: str
    status: VideoStatus
    file_path: str
    media_url: str
    duration_seconds: float
    file_size_bytes: int
    resolution: str
    provider: str = "dry_run_ffmpeg"
    version: int = 1


# =============================================================================
# Layer 6: Quality Assurance & Delivery Contracts (Section 7, 12)
# =============================================================================


class QACheckResult(BaseModel):
    area: str
    passed: bool
    score: float
    details: str


class VideoQAReport(BaseModel):
    video_id: str
    overall_passed: bool
    fidelity_score: float
    media_quality_score: float
    checks: list[QACheckResult] = Field(default_factory=list)
    repair_attempts: int = 0
    repair_target: str | None = None


class DeliveredVideoOutput(BaseModel):
    video_id: str
    concept: ApprovedConcept
    script: VideoScript
    blueprint: EditingBlueprint
    artifact: RenderedVideoArtifact
    qa_report: VideoQAReport


# =============================================================================
# Evaluation & Job Record Contracts (Section 9, 14)
# =============================================================================


class EvaluationMetrics(BaseModel):
    job_id: str
    information_coverage: float
    content_diversity: float
    marginal_information_value: float
    factual_fidelity: float
    duration_fit_rate: float
    operational_reliability: float
    overall_score: float
    notes: list[str] = Field(default_factory=list)


class JobRecord(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.RECEIVED
    requested_count: int = 3
    completed_count: int = 0
    failed_count: int = 0
    dry_run: bool = True
    source_manifest: SourceManifest | None = None
    timeline: SourceTimeline | None = None
    knowledge_base: SourceKnowledgeModel | None = None
    uniqueness_report: UniquenessValidationReport | None = None
    outputs: list[DeliveredVideoOutput] = Field(default_factory=list)
    evaluation: EvaluationMetrics | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
