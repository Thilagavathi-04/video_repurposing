from __future__ import annotations

from app.models.contracts import EvaluationMetrics, JobRecord


class PortfolioEvaluator:
    """Evaluates individual videos and overall portfolio quality (Section 14)."""

    def evaluate_job(self, job: JobRecord) -> EvaluationMetrics:
        outputs = job.outputs
        kb = job.knowledge_base
        uniq = job.uniqueness_report

        if not outputs:
            return EvaluationMetrics(
                job_id=job.job_id,
                information_coverage=0.0,
                content_diversity=0.0,
                marginal_information_value=0.0,
                factual_fidelity=0.0,
                duration_fit_rate=0.0,
                operational_reliability=0.0,
                overall_score=0.0,
                notes=["No video outputs were produced."],
            )

        # 1. Information Coverage: fraction of KB topics/items represented across portfolio
        total_topics = len({t.name for t in kb.topics}) if kb and kb.topics else 1
        covered_topics = len({o.concept.topic for o in outputs})
        coverage = round(min(1.0, covered_topics / max(1, total_topics)), 3)

        # 2. Content Diversity & Marginal Information Value
        if uniq and uniq.pairwise_checks:
            avg_marginal = sum(p.marginal_info_value for p in uniq.pairwise_checks) / len(
                uniq.pairwise_checks
            )
            avg_sem_overlap = sum(p.semantic_overlap for p in uniq.pairwise_checks) / len(
                uniq.pairwise_checks
            )
            diversity = round(max(0.0, 1.0 - avg_sem_overlap), 3)
            marginal_info = round(avg_marginal, 3)
        else:
            diversity = 1.0
            marginal_info = 1.0

        # 3. Factual Fidelity: average QA fidelity score across outputs
        factual_fidelity = round(
            sum(o.qa_report.fidelity_score for o in outputs) / len(outputs), 3
        )

        # 4. Duration Fit Rate: fraction of outputs within target ± 6s
        fit_count = sum(
            1
            for o in outputs
            if abs(o.artifact.duration_seconds - o.concept.target_duration_seconds) <= 6
        )
        duration_fit = round(fit_count / len(outputs), 3)

        # 5. Operational Reliability: completed / requested
        reliability = round(min(1.0, len(outputs) / max(1, job.requested_count)), 3)

        overall = round(
            (0.20 * coverage)
            + (0.20 * diversity)
            + (0.20 * marginal_info)
            + (0.20 * factual_fidelity)
            + (0.10 * duration_fit)
            + (0.10 * reliability),
            3,
        )

        notes = [
            f"Covered {covered_topics}/{total_topics} top-level topics.",
            f"Delivered {len(outputs)}/{job.requested_count} requested videos.",
            f"Average marginal information value: {marginal_info:.2f}.",
        ]
        if uniq and uniq.insufficiency_note:
            notes.append(uniq.insufficiency_note)

        return EvaluationMetrics(
            job_id=job.job_id,
            information_coverage=coverage,
            content_diversity=diversity,
            marginal_information_value=marginal_info,
            factual_fidelity=factual_fidelity,
            duration_fit_rate=duration_fit,
            operational_reliability=reliability,
            overall_score=overall,
            notes=notes,
        )
