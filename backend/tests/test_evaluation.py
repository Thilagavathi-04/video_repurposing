from __future__ import annotations

from pathlib import Path
import pytest

from app.evaluation.evaluator import PortfolioEvaluator
from app.pipeline.orchestrator import PipelineOrchestrator


@pytest.mark.asyncio
async def test_evaluator_computes_portfolio_metrics(
    orchestrator: PipelineOrchestrator, tmp_path: Path
) -> None:
    src = tmp_path / "eval_sample.mp4"
    src.write_bytes(b"DRY_RUN")
    job = orchestrator.create_job("eval_sample.mp4", src, requested_count=4)
    completed = await orchestrator.run_job(job.job_id)

    evaluator = PortfolioEvaluator()
    metrics = evaluator.evaluate_job(completed)

    assert metrics.job_id == completed.job_id
    assert 0.5 <= metrics.information_coverage <= 1.0
    assert 0.5 <= metrics.content_diversity <= 1.0
    assert 0.5 <= metrics.marginal_information_value <= 1.0
    assert metrics.factual_fidelity == 1.0
    assert metrics.duration_fit_rate == 1.0
    assert metrics.operational_reliability == 1.0
    assert metrics.overall_score >= 0.75
