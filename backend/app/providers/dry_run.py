from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from app.models.contracts import (
    ApprovedConcept,
    EditingBlueprint,
    KnowledgeItem,
    KnowledgeItemType,
    OpportunityCandidate,
    RenderedVideoArtifact,
    ScenePlan,
    SourceEvidenceRef,
    SourceKnowledgeModel,
    SourceManifest,
    SourceTimeline,
    SpeakerProfile,
    TimelineSegment,
    TopicNode,
    TopicRelationship,
    VideoScript,
    VideoStatus,
)
from app.providers.base import (
    LLMReasoningProvider,
    VideoAnalyzerProvider,
    VideoGeneratorProvider,
)

logger = logging.getLogger(__name__)


class DryRunTwelveLabsAnalyzer(VideoAnalyzerProvider):
    """Deterministic TwelveLabs simulation producing rich multimodal SourceTimeline."""

    async def analyze_video(self, manifest: SourceManifest) -> SourceTimeline:
        sid = manifest.source_id
        segments = [
            TimelineSegment(
                segment_id=f"{sid}-SEG-001",
                source_id=sid,
                start_seconds=0.0,
                end_seconds=75.0,
                speaker="Dr. Elena Vance",
                transcript=(
                    "Most teams think building an AI agent is about prompt engineering, "
                    "but in production 80% of failures happen in tool execution and state recovery. "
                    "A demo succeeds once; a production system has to recover from partial tool failures."
                ),
                visual_description="Keynote speaker on stage next to architecture slide titled 'Demo vs Production Reliability'.",
                scene_label="Opening Thesis",
                ocr_text="Demo vs Production: 80% tool & state failures",
                confidence=0.96,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-002",
                source_id=sid,
                start_seconds=75.0,
                end_seconds=160.0,
                speaker="Marcus Chen",
                transcript=(
                    "When we sandboxed external tool calls with strict JSON schemas and idempotency keys, "
                    "silent data corruption dropped by 92 percent across three enterprise deployments."
                ),
                visual_description="Screen recording showing JSON schema validation middleware and retry queue metrics.",
                scene_label="Tool Sandboxing Case Study",
                ocr_text="JSON Schema + Idempotency = -92% corruption",
                confidence=0.94,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-003",
                source_id=sid,
                start_seconds=160.0,
                end_seconds=245.0,
                speaker="Dr. Elena Vance",
                transcript=(
                    "Never let one autonomous agent own an entire multi-stage workflow with expensive rendering. "
                    "Use a deterministic central orchestrator for state transitions and retries, "
                    "and invoke AI only for semantic judgment."
                ),
                visual_description="Diagram comparing monolithic autonomous loop against central deterministic orchestrator.",
                scene_label="Orchestration Pattern",
                ocr_text="Deterministic Orchestrator > Monolithic Agent",
                confidence=0.95,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-004",
                source_id=sid,
                start_seconds=245.0,
                end_seconds=330.0,
                speaker="Marcus Chen",
                transcript=(
                    "On latency and cost: routing classification and extraction to a fast flash model "
                    "while reserving reasoning models for planning cut our inference spend by 64 percent "
                    "without losing accuracy on our eval benchmark."
                ),
                visual_description="Bar chart comparing single-model vs tiered-model cost per 1,000 jobs.",
                scene_label="Tiered Model Routing",
                ocr_text="-64% inference cost with tiered routing",
                confidence=0.93,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-005",
                source_id=sid,
                start_seconds=330.0,
                end_seconds=420.0,
                speaker="Dr. Elena Vance",
                transcript=(
                    "Evaluation cannot stop at 'did the code run'. We measure marginal information value: "
                    "if two generated clips repeat the same takeaway with different wording, the second clip fails QA."
                ),
                visual_description="Side-by-side comparison of two scripts flagged for semantic redundancy.",
                scene_label="Portfolio Uniqueness & Eval",
                ocr_text="Marginal Information Value & Semantic Uniqueness",
                confidence=0.95,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-006",
                source_id=sid,
                start_seconds=420.0,
                end_seconds=510.0,
                speaker="Marcus Chen",
                transcript=(
                    "Checkpointing intermediate artifacts like transcripts and knowledge graphs saves hours. "
                    "When a downstream render fails, we repair only the broken stage instead of re-indexing the video."
                ),
                visual_description="Pipeline DAG highlighting checkpointed stages and targeted repair arrow.",
                scene_label="Checkpointing & Targeted Repair",
                ocr_text="Stage-level Checkpoints + Targeted Repair",
                confidence=0.92,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-007",
                source_id=sid,
                start_seconds=510.0,
                end_seconds=600.0,
                speaker="Dr. Elena Vance",
                transcript=(
                    "Always preserve provenance. Every claim in a generated short must trace back to a timestamp "
                    "or be explicitly labeled as a synthesis. Hallucinated citations destroy user trust."
                ),
                visual_description="UI mockup showing clickable timestamp evidence badges next to script lines.",
                scene_label="Provenance & Grounding",
                ocr_text="Evidence Traceability = User Trust",
                confidence=0.97,
            ),
            TimelineSegment(
                segment_id=f"{sid}-SEG-008",
                source_id=sid,
                start_seconds=600.0,
                end_seconds=700.0,
                speaker="Marcus Chen",
                transcript=(
                    "Finally, human-in-the-loop review on the first 50 outputs calibrates your similarity thresholds. "
                    "Automated metrics are only trustworthy once calibrated against human judgment."
                ),
                visual_description="Dashboard showing human calibration curve vs automated cosine thresholds.",
                scene_label="Human Calibration",
                ocr_text="Calibrate thresholds with human review",
                confidence=0.91,
            ),
        ]
        duration = max(manifest.duration_seconds, 700.0)
        return SourceTimeline(
            source_id=sid,
            duration_seconds=duration,
            segments=segments,
            global_summary=(
                f"Technical talk '{manifest.filename}' featuring Dr. Elena Vance and Marcus Chen on "
                "production AI agent reliability, tool sandboxing, deterministic orchestration, "
                "tiered model routing, semantic uniqueness, checkpointing, provenance, and human calibration."
            ),
            provider="dry_run_twelvelabs",
        )


class DryRunGeminiReasoner(LLMReasoningProvider):
    """Deterministic Gemini LLM simulation for Knowledge Base, Planning, and Script Generation."""

    async def build_knowledge_model(self, timeline: SourceTimeline) -> SourceKnowledgeModel:
        sid = timeline.source_id
        topics = [
            TopicNode(
                topic_id="TOP-01",
                name="AI Agent Reliability",
                subtopics=["Tool Execution & Sandboxing", "Deterministic Orchestration", "Checkpointing & Repair"],
                description="Engineering patterns that bridge AI demos and reliable production systems.",
            ),
            TopicNode(
                topic_id="TOP-02",
                name="Cost & Latency Optimization",
                subtopics=["Tiered Model Routing"],
                description="Balancing reasoning quality with inference cost.",
            ),
            TopicNode(
                topic_id="TOP-03",
                name="Content Quality & Grounding",
                subtopics=["Marginal Information Value", "Evidence Provenance", "Human Calibration"],
                description="Ensuring generated outputs are unique, accurate, and traceable.",
            ),
        ]
        relationships = [
            TopicRelationship(source_topic="Tool Execution & Sandboxing", relation="part_of", target_topic="AI Agent Reliability"),
            TopicRelationship(source_topic="Deterministic Orchestration", relation="supports", target_topic="AI Agent Reliability"),
            TopicRelationship(source_topic="Evidence Provenance", relation="supports", target_topic="Content Quality & Grounding"),
            TopicRelationship(source_topic="Human Calibration", relation="follows_from", target_topic="Marginal Information Value"),
        ]

        items: list[KnowledgeItem] = []
        speaker_map: dict[str, list[str]] = {}
        item_specs = [
            (0, KnowledgeItemType.CLAIM, "80% of production AI agent failures occur in tool execution and state recovery rather than prompting.", "AI Agent Reliability", "Tool Execution & Sandboxing"),
            (0, KnowledgeItemType.INSIGHT, "A demo only needs to succeed once, whereas production systems must recover from partial tool failures.", "AI Agent Reliability", "Tool Execution & Sandboxing"),
            (1, KnowledgeItemType.FACT, "Sandboxing tool calls with strict JSON schemas and idempotency keys reduced silent data corruption by 92% across three enterprise deployments.", "AI Agent Reliability", "Tool Execution & Sandboxing"),
            (2, KnowledgeItemType.OPINION, "A single autonomous agent should never own an entire multi-stage workflow with expensive rendering.", "AI Agent Reliability", "Deterministic Orchestration"),
            (2, KnowledgeItemType.DECISION, "Use a deterministic central orchestrator for state transitions and retries, reserving AI for semantic judgment.", "AI Agent Reliability", "Deterministic Orchestration"),
            (3, KnowledgeItemType.FACT, "Routing extraction to a fast flash model and planning to a reasoning model cut inference spend by 64% with no accuracy loss.", "Cost & Latency Optimization", "Tiered Model Routing"),
            (4, KnowledgeItemType.INSIGHT, "Marginal information value measures whether each new video adds a genuinely distinct takeaway rather than reworded repetition.", "Content Quality & Grounding", "Marginal Information Value"),
            (5, KnowledgeItemType.EXAMPLE, "Checkpointing transcripts and knowledge graphs lets failed renders repair only the broken stage instead of re-indexing.", "AI Agent Reliability", "Checkpointing & Repair"),
            (6, KnowledgeItemType.DECISION, "Every material claim in a generated short must trace to a source timestamp or be explicitly marked as synthesis.", "Content Quality & Grounding", "Evidence Provenance"),
            (7, KnowledgeItemType.INSIGHT, "Human review on the first 50 outputs calibrates automated similarity thresholds before scaling.", "Content Quality & Grounding", "Human Calibration"),
        ]

        for idx, (seg_idx, itype, text, topic, subtopic) in enumerate(item_specs, start=1):
            seg = timeline.segments[min(seg_idx, len(timeline.segments) - 1)]
            item_id = f"KI-{idx:03d}"
            items.append(
                KnowledgeItem(
                    item_id=item_id,
                    item_type=itype,
                    content=text,
                    speaker=seg.speaker,
                    source_id=sid,
                    segment_id=seg.segment_id,
                    start_seconds=seg.start_seconds,
                    end_seconds=seg.end_seconds,
                    topic=topic,
                    subtopic=subtopic,
                    is_synthesized=False,
                    confidence=seg.confidence,
                    supporting_context=seg.transcript,
                )
            )
            speaker_map.setdefault(seg.speaker, []).append(item_id)

        speakers = [
            SpeakerProfile(
                speaker_id=f"SPK-{i:02d}",
                name=name,
                role_or_stance="AI Systems Lead" if "Elena" in name else "Product Architect",
                key_themes=list({it.topic for it in items if it.speaker == name}),
                attributed_item_ids=ids,
            )
            for i, (name, ids) in enumerate(speaker_map.items(), start=1)
        ]

        return SourceKnowledgeModel(
            source_id=sid,
            topics=topics,
            relationships=relationships,
            speakers=speakers,
            items=items,
        )

    async def discover_opportunities(
        self, kb: SourceKnowledgeModel, requested_count: int
    ) -> list[OpportunityCandidate]:
        """Generate rich, distinct opportunity candidates grounded in KnowledgeItems."""
        blueprints = [
            (
                "AI Agent Reliability",
                "Tool Execution & Sandboxing",
                "AI Engineer",
                "Why production AI agents fail silently and how schema sandboxing fixes 92% of corruption",
                "Production reliability depends on tool sandboxing and idempotency, not just better prompts.",
                "Backend & AI Engineers",
                [0, 1, 2],
            ),
            (
                "AI Agent Reliability",
                "Deterministic Orchestration",
                "Systems Architect",
                "Stop using one autonomous agent for everything: separate orchestration from AI judgment",
                "Deterministic orchestrators handle retries and state far better than monolithic agent loops.",
                "Tech Leads & Architects",
                [3, 4],
            ),
            (
                "Cost & Latency Optimization",
                "Tiered Model Routing",
                "Engineering Manager",
                "How tiered model routing cuts LLM inference bills by 64% without hurting accuracy",
                "Route extraction to fast models and reserve reasoning models for high-stakes planning.",
                "AI Product Teams",
                [5],
            ),
            (
                "Content Quality & Grounding",
                "Marginal Information Value",
                "Content Strategist",
                "Why 10 reworded clips fail: measuring marginal information value across a video portfolio",
                "True repurposing requires distinct takeaways per video, not rephrased duplicates.",
                "Media & AI Creators",
                [6],
            ),
            (
                "AI Agent Reliability",
                "Checkpointing & Repair",
                "Platform Engineer",
                "Stage-level checkpointing: never re-index a video when only rendering fails",
                "Versioned intermediate artifacts turn expensive pipeline failures into cheap local repairs.",
                "MLOps & Platform Teams",
                [7],
            ),
            (
                "Content Quality & Grounding",
                "Evidence Provenance",
                "Product Trust Lead",
                "Zero hallucinated citations: tracing every short-form claim back to a source timestamp",
                "Timestamp-grounded evidence maps preserve speaker attribution and user trust.",
                "Enterprise AI Builders",
                [8],
            ),
            (
                "Content Quality & Grounding",
                "Human Calibration",
                "Evaluation Lead",
                "How 50 human reviews make automated AI quality gates actually trustworthy",
                "Calibrate automated similarity thresholds against human judgment before full automation.",
                "QA & Eval Engineers",
                [9],
            ),
        ]

        candidates: list[OpportunityCandidate] = []
        limit = max(requested_count + 2, len(blueprints))
        for idx, (topic, subtopic, pov, angle, msg, audience, item_indices) in enumerate(
            blueprints[:limit], start=1
        ):
            refs: list[SourceEvidenceRef] = []
            for i in item_indices:
                if i < len(kb.items):
                    it = kb.items[i]
                    refs.append(
                        SourceEvidenceRef(
                            source_id=it.source_id,
                            segment_id=it.segment_id,
                            start_seconds=it.start_seconds,
                            end_seconds=it.end_seconds,
                            item_id=it.item_id,
                            quote_or_claim=it.content,
                            speaker=it.speaker,
                            confidence=it.confidence,
                        )
                    )
            score = round(0.94 - (idx - 1) * 0.03, 2)
            candidates.append(
                OpportunityCandidate(
                    candidate_id=f"CAND-{idx:03d}",
                    topic=topic,
                    subtopic=subtopic,
                    pov=pov,
                    narrative_angle=angle,
                    core_message=msg,
                    target_audience=audience,
                    richness_score=score,
                    distinctiveness_score=round(0.92 - (idx - 1) * 0.02, 2),
                    evidence_strength=round(0.95 - (idx - 1) * 0.02, 2),
                    completeness_score=0.90,
                    relevance_score=0.88,
                    overall_score=score,
                    source_evidence=refs,
                )
            )
        return candidates

    async def generate_script(
        self, concept: ApprovedConcept, target_duration_seconds: int = 30
    ) -> VideoScript:
        hook = f"Here is a hard truth about {concept.subtopic or concept.topic}: {concept.narrative.split(':')[0]}."
        evidence_quote = (
            concept.source_evidence[0].quote_or_claim
            if concept.source_evidence
            else concept.core_message
        )
        speaker = concept.source_evidence[0].speaker if concept.source_evidence else "the speaker"
        context = f"As {speaker} explains, {evidence_quote}"
        main_insight = f"From a {concept.pov} perspective, {concept.core_message}"
        closing = "Build with grounded evidence and targeted orchestration, not guesswork."

        full_narration = f"{hook} {context} {main_insight} {closing}"
        word_count = len(full_narration.split())
        # ~145 WPM => ~2.4 words/sec
        est_duration = round(max(24.0, min(35.0, word_count / 2.4)), 1)

        seg_ref = (
            f"{concept.source_evidence[0].source_id}@{concept.source_evidence[0].start_seconds:.0f}s"
            if concept.source_evidence
            else None
        )
        scenes = [
            ScenePlan(
                scene_number=1,
                purpose="hook",
                start_seconds=0.0,
                end_seconds=5.0,
                narration_text=hook,
                visual_requirement="Bold kinetic title overlay over speaker close-up",
                source_footage_ref=seg_ref,
                caption_text=hook,
                transition="cut",
            ),
            ScenePlan(
                scene_number=2,
                purpose="context",
                start_seconds=5.0,
                end_seconds=14.0,
                narration_text=context,
                visual_requirement="Source footage with highlighted OCR metric callout",
                source_footage_ref=seg_ref,
                caption_text=context,
                transition="dissolve",
            ),
            ScenePlan(
                scene_number=3,
                purpose="main_insight",
                start_seconds=14.0,
                end_seconds=24.0,
                narration_text=main_insight,
                visual_requirement="Clean architecture diagram callout with key takeaway",
                source_footage_ref=seg_ref,
                caption_text=main_insight,
                transition="slide",
            ),
            ScenePlan(
                scene_number=4,
                purpose="closing_takeaway",
                start_seconds=24.0,
                end_seconds=float(target_duration_seconds),
                narration_text=closing,
                visual_requirement="End card with core message summary",
                source_footage_ref=seg_ref,
                caption_text=closing,
                transition="fade",
            ),
        ]

        return VideoScript(
            video_id=concept.video_id,
            title=concept.title,
            hook=hook,
            context=context,
            main_insight=main_insight,
            closing_takeaway=closing,
            full_narration=full_narration,
            word_count=word_count,
            estimated_duration_seconds=est_duration,
            scenes=scenes,
            source_citations=concept.source_evidence,
        )


class DryRunVideoGenerator(VideoGeneratorProvider):
    """Generates a valid playable MP4 in dry-run mode using FFmpeg (or minimal MP4 fallback)."""

    async def render_video(
        self,
        job_id: str,
        concept: ApprovedConcept,
        script: VideoScript,
        blueprint: EditingBlueprint,
        output_path: Path,
        source_manifest: SourceManifest,
    ) -> RenderedVideoArtifact:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        duration = float(concept.target_duration_seconds or 30)
        # Keep dry-run render super fast (e.g., 5s synthetic clip with metadata, or 30s if quick)
        # Actually ffmpeg lavfi color/testsrc for 30s at 540x960 ultrafast takes <0.5s!
        width, height = blueprint.resolution.split("x")
        palette = ["0x1e293b", "0x0f172a", "0x1e1b4b", "0x064e3b", "0x312e81", "0x3f1d38"]
        idx = sum(ord(c) for c in concept.video_id) % len(palette)
        bg_color = palette[idx]

        ffmpeg_bin = shutil.which("ffmpeg")
        rendered_ok = False
        src_path = Path(source_manifest.file_path)

        # If a real uploaded video file exists (>1KB), extract an actual cropped clip from it!
        if (
            ffmpeg_bin
            and source_manifest.modality == "video"
            and src_path.exists()
            and src_path.stat().st_size > 1024
        ):
            src_dur = max(1.0, source_manifest.duration_seconds or 30.0)
            ev_start = (
                concept.source_evidence[0].start_seconds
                if concept.source_evidence
                else 0.0
            )
            # Spread clips across the real video duration so each VID-00k gets a distinct segment
            idx_num = sum(ord(c) for c in concept.video_id) % 7
            offset = (ev_start + idx_num * max(3.0, src_dur / 8.0)) % max(1.0, src_dur - 5.0)
            clip_dur = min(duration, max(3.0, src_dur - offset))
            clip_cmd = [
                ffmpeg_bin,
                "-y",
                "-ss",
                f"{offset:.2f}",
                "-i",
                str(src_path),
                "-t",
                f"{clip_dur:.2f}",
                "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                str(output_path),
            ]
            try:
                proc = subprocess.run(
                    clip_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=60,
                    check=False,
                )
                if proc.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                    rendered_ok = True
                    duration = round(clip_dur, 1)
            except Exception as exc:
                logger.warning("FFmpeg real-video clip failed (%s), falling back.", exc)

        if not rendered_ok and ffmpeg_bin:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c={bg_color}:s={width}x{height}:d={int(duration)}:r={blueprint.fps}",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=220:sample_rate=44100:duration={int(duration)}",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "64k",
                "-shortest",
                str(output_path),
            ]
            try:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=30,
                    check=False,
                )
                if proc.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
                    rendered_ok = True
            except Exception as exc:
                logger.warning("FFmpeg dry-run render failed (%s), using stub MP4.", exc)

        if not rendered_ok:
            # Minimal valid MP4 header stub so tests/UI still have a non-empty file
            output_path.write_bytes(b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom")

        size_bytes = output_path.stat().st_size
        return RenderedVideoArtifact(
            video_id=concept.video_id,
            status=VideoStatus.QA_PASSED,
            file_path=str(output_path),
            media_url=f"/api/v1/media/{job_id}/videos/{output_path.name}",
            duration_seconds=duration,
            file_size_bytes=size_bytes,
            resolution=blueprint.resolution,
            provider="dry_run_ffmpeg" if rendered_ok else "dry_run_stub",
            version=1,
        )
