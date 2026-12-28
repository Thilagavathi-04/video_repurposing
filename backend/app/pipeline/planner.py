from __future__ import annotations

from app.models.contracts import (
    ApprovedConcept,
    OpportunityCandidate,
    SourceKnowledgeModel,
)
from app.providers.base import LLMReasoningProvider


def _token_set(text: str) -> set[str]:
    return {w.strip(".,!?:;\"'()").lower() for w in text.split() if len(w.strip(".,!?:;\"'()")) > 3}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class ContentPlannerLayer:
    """Layer 3: Opportunity discovery and portfolio-level selection."""

    def __init__(
        self,
        reasoner: LLMReasoningProvider,
        redundancy_lambda: float = 0.50,
    ) -> None:
        self.reasoner = reasoner
        self.redundancy_lambda = redundancy_lambda

    async def discover_and_select_portfolio(
        self,
        kb: SourceKnowledgeModel,
        requested_count: int,
        target_duration_seconds: int = 30,
    ) -> tuple[list[ApprovedConcept], list[OpportunityCandidate]]:
        candidates = await self.reasoner.discover_opportunities(kb, requested_count)
        if not candidates:
            return [], []

        selected: list[OpportunityCandidate] = []
        remaining = list(candidates)

        # Greedy portfolio optimization: Maximize Coverage + Diversity + Quality - lambda * Redundancy
        while remaining and len(selected) < requested_count:
            best_cand = None
            best_score = -1e9
            for cand in remaining:
                quality = cand.overall_score
                if not selected:
                    diversity = 1.0
                    redundancy = 0.0
                else:
                    cand_tokens = _token_set(f"{cand.topic} {cand.subtopic} {cand.core_message} {cand.narrative_angle}")
                    max_sim = max(
                        _jaccard(
                            cand_tokens,
                            _token_set(f"{s.topic} {s.subtopic} {s.core_message} {s.narrative_angle}"),
                        )
                        for s in selected
                    )
                    diversity = 1.0 - max_sim
                    redundancy = max_sim
                objective = (0.35 * cand.richness_score) + (0.35 * diversity) + (0.30 * quality) - (
                    self.redundancy_lambda * redundancy
                )
                if objective > best_score:
                    best_score = objective
                    best_cand = cand

            if best_cand is None:
                break
            selected.append(best_cand)
            remaining.remove(best_cand)

        approved: list[ApprovedConcept] = []
        for idx, cand in enumerate(selected, start=1):
            video_types = [
                "Educational explainer",
                "Technical explanation",
                "Business insight",
                "Opinion or debate",
                "Storytelling",
                "Interview highlight",
            ]
            approved.append(
                ApprovedConcept(
                    video_id=f"VID-{idx:03d}",
                    title=cand.narrative_angle[:90],
                    topic=cand.topic,
                    subtopic=cand.subtopic,
                    pov=cand.pov,
                    narrative=cand.narrative_angle,
                    core_message=cand.core_message,
                    target_duration_seconds=target_duration_seconds,
                    video_type=video_types[(idx - 1) % len(video_types)],
                    source_evidence=cand.source_evidence,
                    uniqueness_status="approved",
                    portfolio_score=cand.overall_score,
                )
            )

        return approved, remaining
