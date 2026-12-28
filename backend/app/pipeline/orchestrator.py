from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from uuid import uuid4

from app.config import Settings, get_app_config
from app.evaluation.evaluator import PortfolioEvaluator
from app.models.contracts import (
    DeliveredVideoOutput,
    JobRecord,
    JobStatus,
)
from app.pipeline.ingestion import IngestionLayer
from app.pipeline.knowledge_base import KnowledgeBaseLayer
from app.pipeline.planner import ContentPlannerLayer
from app.pipeline.production import VideoProductionLayer
from app.pipeline.qa import QualityAssuranceLayer
from app.pipeline.uniqueness import UniquenessValidationLayer
from app.providers.gemini import GeminiReasoningProvider, GeminiVideoGenerator
from app.providers.twelvelabs import TwelveLabsVideoAnalyzer
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """Central stateful workflow orchestrator managing the 6-layer pipeline."""

    def __init__(
        self,
        settings: Settings,
        db: JobDatabase,
        artifact_store: ArtifactStore,
    ) -> None:
        self.settings = settings
        self.db = db
        self.artifact_store = artifact_store
        self.app_cfg = get_app_config()

        analyzer = TwelveLabsVideoAnalyzer(settings)
        reasoner = GeminiReasoningProvider(settings)
        generator = GeminiVideoGenerator(settings)

        pipeline_cfg = self.app_cfg.get("pipeline", {})
        video_cfg = self.app_cfg.get("video", {})
        uniq_cfg = self.app_cfg.get("uniqueness", {})

        self.ingestion = IngestionLayer(analyzer)
        self.kb_layer = KnowledgeBaseLayer(reasoner)
        self.planner = ContentPlannerLayer(
            reasoner,
            redundancy_lambda=pipeline_cfg.get("portfolio_optimization", {}).get(
                "redundancy_penalty_lambda", 0.50
            ),
        )
        self.uniqueness = UniquenessValidationLayer(
            max_semantic_overlap=uniq_cfg.get("max_semantic_overlap", 0.68),
            max_topic_overlap=uniq_cfg.get("max_topic_overlap", 0.75),
            min_marginal_info_value=uniq_cfg.get("min_marginal_info_value", 0.35),
            max_retries=pipeline_cfg.get("max_uniqueness_retries", 3),
        )
        resolution = (
            video_cfg.get("dry_run_resolution", "540x960")
            if settings.dry_run
            else video_cfg.get("output_resolution", "1080x1920")
        )
        self.production = VideoProductionLayer(
            reasoner=reasoner,
            generator=generator,
            artifact_store=artifact_store,
            resolution=resolution,
            aspect_ratio=video_cfg.get("default_aspect_ratio", "9:16"),
            fps=video_cfg.get("dry_run_fps", 24),
            max_concurrent=pipeline_cfg.get("max_concurrent_productions", 3),
        )
        self.qa = QualityAssuranceLayer(
            target_duration_seconds=video_cfg.get("target_duration_seconds", 30),
            duration_tolerance_seconds=video_cfg.get("duration_tolerance_seconds", 6),
        )
        self.evaluator = PortfolioEvaluator()

    def create_job(
        self,
        source_filename: str,
        file_path: Path,
        requested_count: int = 3,
    ) -> JobRecord:
        job_id = f"job-{uuid4().hex[:10]}"
        source_id = f"SRC-{uuid4().hex[:6].upper()}"
        manifest = self.ingestion.validate_and_create_manifest(
            source_id=source_id,
            filename=source_filename,
            file_path=file_path,
            dry_run=self.settings.dry_run,
        )
        job = JobRecord(
            job_id=job_id,
            status=JobStatus.RECEIVED,
            requested_count=requested_count,
            dry_run=self.settings.dry_run,
            source_manifest=manifest,
        )
        self.db.save_job(job)
        self.artifact_store.save_json_artifact(job_id, "manifest", manifest)
        return job

    async def run_job(self, job_id: str, target_duration_seconds: int = 30) -> JobRecord:
        job = self.db.get_job(job_id)
        if not job or not job.source_manifest:
            raise ValueError(f"Job '{job_id}' not found or missing source manifest.")

        try:
            # Layer 1: Ingestion & TwelveLabs Source Understanding
            job.status = JobStatus.INGESTING
            self.db.save_job(job)

            job.status = JobStatus.UNDERSTANDING
            self.db.save_job(job)
            timeline = await self.ingestion.extract_timeline(job.source_manifest)
            job.timeline = timeline
            self.artifact_store.save_json_artifact(job_id, "source_timeline", timeline)
            self.db.save_job(job)

            # Layer 2: Knowledge Base Construction
            kb = await self.kb_layer.build(timeline)
            job.knowledge_base = kb
            self.artifact_store.save_json_artifact(job_id, "knowledge_base", kb)
            self.db.save_job(job)

            # Layer 3: Content Planning & Portfolio Selection
            job.status = JobStatus.PLANNING
            self.db.save_job(job)
            approved_concepts, backups = await self.planner.discover_and_select_portfolio(
                kb,
                requested_count=job.requested_count,
                target_duration_seconds=target_duration_seconds,
            )

            # Layer 4: Uniqueness & Redundancy Validation
            job.status = JobStatus.UNIQUENESS_VALIDATION
            self.db.save_job(job)
            validated_concepts, uniq_report = self.uniqueness.validate_portfolio(
                approved_concepts,
                backups,
                requested_count=job.requested_count,
            )
            job.uniqueness_report = uniq_report
            self.artifact_store.save_json_artifact(job_id, "uniqueness_report", uniq_report)
            self.db.save_job(job)

            # Layer 5: Parallel Independent Video Production
            job.status = JobStatus.PRODUCTION
            self.db.save_job(job)
            production_results = await asyncio.gather(
                *[
                    self.production.produce_single_video(
                        job_id=job_id,
                        concept=concept,
                        source_manifest=job.source_manifest,
                    )
                    for concept in validated_concepts
                ]
            )

            # Layer 6: Quality Assurance & Targeted Repair
            job.status = JobStatus.QUALITY_CHECK
            self.db.save_job(job)
            outputs: list[DeliveredVideoOutput] = []
            for concept, (script, blueprint, artifact) in zip(validated_concepts, production_results):
                qa_report = self.qa.evaluate_video(concept, script, blueprint, artifact)
                if not qa_report.overall_passed and qa_report.repair_target:
                    # Single bounded targeted repair attempt
                    script, blueprint, artifact = await self.production.produce_single_video(
                        job_id=job_id,
                        concept=concept,
                        source_manifest=job.source_manifest,
                        version=2,
                    )
                    qa_report = self.qa.evaluate_video(concept, script, blueprint, artifact)
                    qa_report.repair_attempts = 1

                delivered = self.qa.build_delivered_output(
                    concept, script, blueprint, artifact, qa_report
                )
                outputs.append(delivered)

            job.outputs = outputs
            job.completed_count = sum(1 for o in outputs if o.qa_report.overall_passed)
            job.failed_count = len(outputs) - job.completed_count

            # Automated Portfolio Evaluation
            job.evaluation = self.evaluator.evaluate_job(job)
            self.artifact_store.save_json_artifact(job_id, "evaluation", job.evaluation)

            if job.completed_count == job.requested_count:
                job.status = JobStatus.COMPLETED
            elif job.completed_count > 0:
                job.status = JobStatus.PARTIAL_COMPLETED
            else:
                job.status = JobStatus.FAILED

            self.db.save_job(job)
            return job
        except Exception as exc:
            logger.exception("Pipeline failed for job %s", job_id)
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            self.db.save_job(job)
            raise
