from __future__ import annotations

from app.models.contracts import (
    ApprovedConcept,
    OpportunityCandidate,
    PairwiseOverlapResult,
    UniquenessDecision,
    UniquenessValidationReport,
)


def _tokens(text: str) -> set[str]:
    return {w.strip(".,!?:;\"'()").lower() for w in text.split() if len(w.strip(".,!?:;\"'()")) > 2}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return round(len(a & b) / len(a | b), 3)


class UniquenessValidationLayer:
    """Layer 4: Multi-dimensional uniqueness and redundancy validation with iterative replacement."""

    def __init__(
        self,
        max_semantic_overlap: float = 0.68,
        max_topic_overlap: float = 0.75,
        min_marginal_info_value: float = 0.35,
        max_retries: int = 3,
    ) -> None:
        self.max_semantic_overlap = max_semantic_overlap
        self.max_topic_overlap = max_topic_overlap
        self.min_marginal_info_value = min_marginal_info_value
        self.max_retries = max_retries

    def evaluate_pair(self, a: ApprovedConcept, b: ApprovedConcept) -> PairwiseOverlapResult:
        topic_ov = _jaccard(_tokens(f"{a.topic} {a.subtopic}"), _tokens(f"{b.topic} {b.subtopic}"))
        semantic_ov = _jaccard(_tokens(a.core_message), _tokens(b.core_message))
        narrative_ov = _jaccard(_tokens(a.narrative), _tokens(b.narrative))
        pov_ov = 1.0 if a.pov.lower() == b.pov.lower() else 0.0

        a_items = {e.item_id for e in a.source_evidence}
        b_items = {e.item_id for e in b.source_evidence}
        info_ov = round(len(a_items & b_items) / len(a_items | b_items), 3) if (a_items | b_items) else 0.0

        a_segs = {e.segment_id for e in a.source_evidence}
        b_segs = {e.segment_id for e in b.source_evidence}
        src_ov = round(len(a_segs & b_segs) / len(a_segs | b_segs), 3) if (a_segs | b_segs) else 0.0

        audience_ov = round((semantic_ov + narrative_ov) / 2.0, 3)
        marginal_info = round(max(0.0, 1.0 - max(semantic_ov, info_ov * 0.85)), 3)

        if semantic_ov > self.max_semantic_overlap or marginal_info < self.min_marginal_info_value:
            decision = UniquenessDecision.REPLACE
            reason = f"Semantic overlap ({semantic_ov}) or low marginal info value ({marginal_info})."
        elif topic_ov > self.max_topic_overlap and narrative_ov > 0.65:
            decision = UniquenessDecision.REVISE
            reason = f"High topic ({topic_ov}) and narrative ({narrative_ov}) overlap."
        else:
            decision = UniquenessDecision.ACCEPT
            reason = "Distinct takeaway, narrative, and viewer value."

        return PairwiseOverlapResult(
            video_a_id=a.video_id,
            video_b_id=b.video_id,
            topic_overlap=topic_ov,
            semantic_overlap=semantic_ov,
            narrative_overlap=narrative_ov,
            information_overlap=info_ov,
            pov_overlap=pov_ov,
            audience_value_overlap=audience_ov,
            source_overlap=src_ov,
            marginal_info_value=marginal_info,
            decision=decision,
            reason=reason,
        )

    def validate_portfolio(
        self,
        concepts: list[ApprovedConcept],
        backup_candidates: list[OpportunityCandidate],
        requested_count: int,
    ) -> tuple[list[ApprovedConcept], UniquenessValidationReport]:
        portfolio = list(concepts)
        backups = list(backup_candidates)
        rejected: list[dict[str, str]] = []
        retries_used = 0
        pairwise_checks: list[PairwiseOverlapResult] = []

        for attempt in range(self.max_retries + 1):
            pairwise_checks = []
            conflict_idx: int | None = None
            conflict_reason = ""

            for i in range(len(portfolio)):
                for j in range(i + 1, len(portfolio)):
                    res = self.evaluate_pair(portfolio[i], portfolio[j])
                    pairwise_checks.append(res)
                    if res.decision in {UniquenessDecision.REPLACE, UniquenessDecision.REVISE}:
                        conflict_idx = j
                        conflict_reason = res.reason
                        break
                if conflict_idx is not None:
                    break

            if conflict_idx is None:
                break

            retries_used = attempt + 1
            removed = portfolio.pop(conflict_idx)
            rejected.append({"video_id": removed.video_id, "title": removed.title, "reason": conflict_reason})

            if backups:
                replacement = backups.pop(0)
                portfolio.append(
                    ApprovedConcept(
                        video_id=removed.video_id,
                        title=replacement.narrative_angle[:90],
                        topic=replacement.topic,
                        subtopic=replacement.subtopic,
                        pov=replacement.pov,
                        narrative=replacement.narrative_angle,
                        core_message=replacement.core_message,
                        target_duration_seconds=removed.target_duration_seconds,
                        video_type=removed.video_type,
                        source_evidence=replacement.source_evidence,
                        uniqueness_status="revised",
                        portfolio_score=replacement.overall_score,
                    )
                )

        insufficiency_note = None
        if len(portfolio) < requested_count:
            insufficiency_note = (
                f"Source supports {len(portfolio)} meaningfully distinct videos "
                f"out of {requested_count} requested (no filler fabricated)."
            )

        report = UniquenessValidationReport(
            passed=len(portfolio) > 0 and all(
                c.decision == UniquenessDecision.ACCEPT for c in pairwise_checks
            ),
            requested_count=requested_count,
            approved_count=len(portfolio),
            retries_used=retries_used,
            pairwise_checks=pairwise_checks,
            rejected_candidates=rejected,
            insufficiency_note=insufficiency_note,
        )
        return portfolio, report
