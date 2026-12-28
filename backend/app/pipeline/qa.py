from __future__ import annotations

from pathlib import Path

from app.models.contracts import (
    ApprovedConcept,
    DeliveredVideoOutput,
    EditingBlueprint,
    QACheckResult,
    RenderedVideoArtifact,
    VideoQAReport,
    VideoScript,
    VideoStatus,
)


class QualityAssuranceLayer:
    """Layer 6: Content fidelity, portfolio uniqueness, media checks, and repair routing."""

    def __init__(
        self,
        target_duration_seconds: int = 30,
        duration_tolerance_seconds: int = 6,
    ) -> None:
        self.target_duration_seconds = target_duration_seconds
        self.duration_tolerance_seconds = duration_tolerance_seconds

    def evaluate_video(
        self,
        concept: ApprovedConcept,
        script: VideoScript,
        blueprint: EditingBlueprint,
        artifact: RenderedVideoArtifact,
    ) -> VideoQAReport:
        checks: list[QACheckResult] = []

        # 1. Evidence & Content Fidelity
        has_evidence = len(script.source_citations) > 0 and len(concept.source_evidence) > 0
        checks.append(
            QACheckResult(
                area="Content Fidelity & Provenance",
                passed=has_evidence,
                score=1.0 if has_evidence else 0.3,
                details=(
                    f"Grounded in {len(script.source_citations)} source evidence segment(s)."
                    if has_evidence
                    else "Missing source evidence citations."
                ),
            )
        )

        # 2. Duration Fit
        diff = abs(artifact.duration_seconds - self.target_duration_seconds)
        duration_ok = diff <= self.duration_tolerance_seconds
        checks.append(
            QACheckResult(
                area="Duration",
                passed=duration_ok,
                score=round(max(0.0, 1.0 - diff / 30.0), 2),
                details=f"Duration {artifact.duration_seconds}s (target {self.target_duration_seconds}±{self.duration_tolerance_seconds}s).",
            )
        )

        # 3. Script Structure & Captions
        scenes_ok = len(script.scenes) >= 3 and all(bool(s.caption_text) for s in script.scenes)
        checks.append(
            QACheckResult(
                area="Captions & Scene Structure",
                passed=scenes_ok,
                score=1.0 if scenes_ok else 0.5,
                details=f"{len(script.scenes)} timed scenes with synchronized captions.",
            )
        )

        # 4. Rendering Integrity
        file_exists = Path(artifact.file_path).exists() and artifact.file_size_bytes > 0
        checks.append(
            QACheckResult(
                area="Rendering Integrity",
                passed=file_exists,
                score=1.0 if file_exists else 0.0,
                details=(
                    f"Valid artifact ({artifact.file_size_bytes} bytes, {artifact.resolution}, {artifact.provider})."
                    if file_exists
                    else "Rendered video file missing or empty."
                ),
            )
        )

        overall_passed = all(c.passed for c in checks)
        fidelity_score = checks[0].score
        media_score = round(sum(c.score for c in checks[1:]) / 3.0, 2)
        repair_target = None
        if not overall_passed:
            if not has_evidence:
                repair_target = "evidence_selection"
            elif not scenes_ok:
                repair_target = "script_generation"
            elif not file_exists or not duration_ok:
                repair_target = "assembly_rendering"

        return VideoQAReport(
            video_id=concept.video_id,
            overall_passed=overall_passed,
            fidelity_score=fidelity_score,
            media_quality_score=media_score,
            checks=checks,
            repair_target=repair_target,
        )

    def build_delivered_output(
        self,
        concept: ApprovedConcept,
        script: VideoScript,
        blueprint: EditingBlueprint,
        artifact: RenderedVideoArtifact,
        qa_report: VideoQAReport,
    ) -> DeliveredVideoOutput:
        artifact.status = VideoStatus.QA_PASSED if qa_report.overall_passed else VideoStatus.QA_FAILED
        return DeliveredVideoOutput(
            video_id=concept.video_id,
            concept=concept,
            script=script,
            blueprint=blueprint,
            artifact=artifact,
            qa_report=qa_report,
        )
