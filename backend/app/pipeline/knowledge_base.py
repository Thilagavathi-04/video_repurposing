from __future__ import annotations

from app.models.contracts import SourceKnowledgeModel, SourceTimeline
from app.providers.base import LLMReasoningProvider


class KnowledgeBaseLayer:
    """Layer 2: Content intelligence transforming SourceTimeline into SourceKnowledgeModel."""

    def __init__(self, reasoner: LLMReasoningProvider) -> None:
        self.reasoner = reasoner

    async def build(self, timeline: SourceTimeline) -> SourceKnowledgeModel:
        kb = await self.reasoner.build_knowledge_model(timeline)
        # Ensure every item has valid provenance
        valid_segments = {seg.segment_id for seg in timeline.segments}
        for item in kb.items:
            if item.segment_id not in valid_segments and timeline.segments:
                item.segment_id = timeline.segments[0].segment_id
        return kb
