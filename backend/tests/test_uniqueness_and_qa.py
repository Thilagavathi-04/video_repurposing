from __future__ import annotations

from app.models.contracts import (
    ApprovedConcept,
    OpportunityCandidate,
    SourceEvidenceRef,
    UniquenessDecision,
)
from app.pipeline.uniqueness import UniquenessValidationLayer


def _ev(item_id: str, seg_id: str) -> SourceEvidenceRef:
    return SourceEvidenceRef(
        source_id="SRC-1",
        segment_id=seg_id,
        start_seconds=0.0,
        end_seconds=30.0,
        item_id=item_id,
        quote_or_claim="Evidence claim",
    )


def test_uniqueness_replaces_duplicate_concept() -> None:
    layer = UniquenessValidationLayer(max_semantic_overlap=0.5, min_marginal_info_value=0.4)

    c1 = ApprovedConcept(
        video_id="VID-001",
        title="Tool Sandboxing Fixes Agent Corruption",
        topic="AI Agent Reliability",
        subtopic="Tool Sandboxing",
        pov="AI Engineer",
        narrative="How schema sandboxing prevents silent corruption",
        core_message="Use JSON schemas and idempotency keys for tool reliability.",
        source_evidence=[_ev("KI-1", "SEG-1")],
    )
    c2_dup = ApprovedConcept(
        video_id="VID-002",
        title="JSON Schemas Stop Agent Corruption",
        topic="AI Agent Reliability",
        subtopic="Tool Sandboxing",
        pov="AI Engineer",
        narrative="How schema sandboxing prevents silent corruption",
        core_message="Use JSON schemas and idempotency keys for tool reliability.",
        source_evidence=[_ev("KI-1", "SEG-1")],
    )
    backup = OpportunityCandidate(
        candidate_id="CAND-BACKUP",
        topic="Cost Optimization",
        subtopic="Tiered Routing",
        pov="Engineering Manager",
        narrative_angle="Tiered model routing cuts LLM inference cost by 64%",
        core_message="Route extraction to flash models and planning to reasoning models.",
        source_evidence=[_ev("KI-6", "SEG-4")],
    )

    pair = layer.evaluate_pair(c1, c2_dup)
    assert pair.decision == UniquenessDecision.REPLACE

    validated, report = layer.validate_portfolio([c1, c2_dup], [backup], requested_count=2)
    assert len(validated) == 2
    assert report.passed is True
    assert report.retries_used >= 1
    assert len(report.rejected_candidates) == 1
    assert validated[1].topic == "Cost Optimization"
