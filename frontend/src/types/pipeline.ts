export interface HealthResponse {
  status: string;
  dry_run: boolean;
  env: string;
  providers: {
    video_analysis: string;
    llm_reasoning: string;
    video_generation: string;
  };
}

export interface SampleVideoInfo {
  sample_id: string;
  filename: string;
  title: string;
  duration_seconds: number;
  description: string;
  file_exists: boolean;
}

export interface KnowledgeItem {
  item_id: string;
  item_type: string;
  content: string;
  speaker: string;
  segment_id: string;
  start_seconds: number;
  end_seconds: number;
  topic: string;
  subtopic: string;
  confidence: number;
}

export interface TopicNode {
  topic_id: string;
  name: string;
  subtopics: string[];
  description: string;
}

export interface SpeakerProfile {
  speaker_id: string;
  name: string;
  role_or_stance: string;
  key_themes: string[];
}

export interface SourceKnowledgeModel {
  source_id: string;
  topics: TopicNode[];
  speakers: SpeakerProfile[];
  items: KnowledgeItem[];
}

export interface SourceEvidenceRef {
  source_id: string;
  segment_id: string;
  start_seconds: number;
  end_seconds: number;
  item_id: string;
  quote_or_claim: string;
  speaker: string;
  confidence: number;
}

export interface ApprovedConcept {
  video_id: string;
  title: string;
  topic: string;
  subtopic: string;
  pov: string;
  narrative: string;
  core_message: string;
  target_duration_seconds: number;
  video_type: string;
  source_evidence: SourceEvidenceRef[];
  uniqueness_status: string;
  portfolio_score: number;
}

export interface ScenePlan {
  scene_number: number;
  purpose: string;
  start_seconds: number;
  end_seconds: number;
  narration_text: string;
  visual_requirement: string;
  caption_text: string;
}

export interface VideoScript {
  video_id: string;
  title: string;
  hook: string;
  context: string;
  main_insight: string;
  closing_takeaway: string;
  full_narration: string;
  word_count: number;
  estimated_duration_seconds: number;
  scenes: ScenePlan[];
  source_citations: SourceEvidenceRef[];
}

export interface QACheckResult {
  area: string;
  passed: boolean;
  score: number;
  details: string;
}

export interface VideoQAReport {
  video_id: string;
  overall_passed: boolean;
  fidelity_score: number;
  media_quality_score: number;
  checks: QACheckResult[];
  repair_attempts: number;
}

export interface RenderedVideoArtifact {
  video_id: string;
  status: string;
  file_path: string;
  media_url: string;
  duration_seconds: number;
  file_size_bytes: number;
  resolution: string;
  provider: string;
}

export interface DeliveredVideoOutput {
  video_id: string;
  concept: ApprovedConcept;
  script: VideoScript;
  artifact: RenderedVideoArtifact;
  qa_report: VideoQAReport;
}

export interface UniquenessValidationReport {
  passed: boolean;
  requested_count: number;
  approved_count: number;
  retries_used: number;
  insufficiency_note: string | null;
}

export interface EvaluationMetrics {
  job_id: string;
  information_coverage: number;
  content_diversity: number;
  marginal_information_value: number;
  factual_fidelity: number;
  duration_fit_rate: number;
  operational_reliability: number;
  overall_score: number;
  notes: string[];
}

export interface JobRecord {
  job_id: string;
  status: string;
  requested_count: number;
  completed_count: number;
  failed_count: number;
  dry_run: boolean;
  knowledge_base: SourceKnowledgeModel | null;
  uniqueness_report: UniquenessValidationReport | null;
  outputs: DeliveredVideoOutput[];
  evaluation: EvaluationMetrics | null;
  error_message?: string | null;
  created_at: string;
}

export interface JobSummary {
  job_id: string;
  status: string;
  requested_count: number;
  completed_count: number;
  dry_run: boolean;
  source_filename: string | null;
  created_at: string;
}

export interface ChatHistoryEntry {
  id: string;
  title: string;
  sourceFilename: string;
  inputType: "upload" | "sample";
  fileSizeBytes?: number;
  requestedCount: number;
  createdAt: string;
  status: string;
  job: JobRecord | null;
}
