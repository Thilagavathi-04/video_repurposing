import { useEffect, useState } from "react";
import {
  fetchHealth,
  fetchJobDetail,
  fetchJobs,
  fetchSamples,
  populateSampleJob,
  runSampleJob
} from "./api/client";
import { EvaluationDashboard } from "./components/EvaluationDashboard";
import { KnowledgeBaseView } from "./components/KnowledgeBaseView";
import { PipelineStepper } from "./components/PipelineStepper";
import { QAReportModal } from "./components/QAReportModal";
import { VideoResultsGrid } from "./components/VideoResultsGrid";
import type {
  DeliveredVideoOutput,
  HealthResponse,
  JobRecord,
  JobSummary,
  SampleVideoInfo
} from "./types/pipeline";

type Tab = "videos" | "kb" | "evaluation";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [samples, setSamples] = useState<SampleVideoInfo[]>([]);
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [activeJob, setActiveJob] = useState<JobRecord | null>(null);
  const [selectedSample, setSelectedSample] = useState("ai_agents_in_production_keynote.mp4");
  const [requestedCount, setRequestedCount] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("videos");
  const [inspectOutput, setInspectOutput] = useState<DeliveredVideoOutput | null>(null);

  const refreshJobs = async () => {
    const list = await fetchJobs();
    setJobs(list);
    if (list.length > 0 && !activeJob) {
      const detail = await fetchJobDetail(list[0].job_id);
      setActiveJob(detail);
    }
  };

  useEffect(() => {
    Promise.all([fetchHealth(), fetchSamples(), fetchJobs()])
      .then(async ([h, s, j]) => {
        setHealth(h);
        setSamples(s);
        if (s.length > 0) setSelectedSample(s[0].filename);
        setJobs(j);
        if (j.length > 0) {
          const detail = await fetchJobDetail(j[0].job_id);
          setActiveJob(detail);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to connect to backend"));
  }, []);

  const handleRunPipeline = async () => {
    setLoading(true);
    setError(null);
    try {
      const job = await runSampleJob(selectedSample, requestedCount, 30);
      setActiveJob(job);
      await refreshJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pipeline execution failed");
    } finally {
      setLoading(false);
    }
  };

  const handlePopulateSample = async () => {
    setLoading(true);
    setError(null);
    try {
      const job = await populateSampleJob(requestedCount);
      setActiveJob(job);
      await refreshJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to populate sample");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectJob = async (jobId: string) => {
    setLoading(true);
    try {
      const detail = await fetchJobDetail(jobId);
      setActiveJob(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1 style={{ margin: 0, fontSize: 22 }}>Multi-Video Content Repurposing Studio</h1>
          <p style={{ margin: "4px 0 0", color: "var(--muted)", fontSize: 13 }}>
            Video &rarr; TwelveLabs &rarr; Knowledge Base &rarr; Gemini LLM &rarr; N Scripts &rarr; Video Generation
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span className={`badge ${health?.dry_run ? "dryrun" : ""}`}>
            {health?.dry_run ? "DRY RUN MODE (No API Keys)" : "LIVE API MODE"}
          </span>
          {health && (
            <span className="badge">
              {health.providers.video_analysis} / {health.providers.llm_reasoning}
            </span>
          )}
        </div>
      </header>

      {error && (
        <div className="card" style={{ borderColor: "var(--danger)", color: "#fca5a5" }}>
          {error}
        </div>
      )}

      <section className="card">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "end" }}>
          <div style={{ flex: "1 1 280px" }}>
            <label htmlFor="sample-select" style={{ display: "block", fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
              Source Video (Sample)
            </label>
            <select
              id="sample-select"
              className="select"
              style={{ width: "100%" }}
              value={selectedSample}
              onChange={(e) => setSelectedSample(e.target.value)}
            >
              {samples.map((s) => (
                <option key={s.sample_id} value={s.filename}>
                  {s.title} ({Math.round(s.duration_seconds / 60)}m)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="count-input" style={{ display: "block", fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
              Target Videos (N)
            </label>
            <input
              id="count-input"
              type="number"
              min={1}
              max={7}
              className="input"
              style={{ width: 90 }}
              value={requestedCount}
              onChange={(e) => setRequestedCount(Number(e.target.value) || 3)}
            />
          </div>

          <button type="button" className="btn" disabled={loading} onClick={handleRunPipeline}>
            {loading ? "Running Pipeline..." : "Generate N Videos"}
          </button>

          <button
            type="button"
            className="btn btn-secondary"
            disabled={loading}
            onClick={handlePopulateSample}
          >
            Populate Sample Run
          </button>

          {jobs.length > 0 && (
            <div>
              <label htmlFor="history-select" style={{ display: "block", fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
                Recent Jobs
              </label>
              <select
                id="history-select"
                className="select"
                value={activeJob?.job_id || ""}
                onChange={(e) => handleSelectJob(e.target.value)}
              >
                {jobs.map((j) => (
                  <option key={j.job_id} value={j.job_id}>
                    {j.job_id} ({j.completed_count}/{j.requested_count} videos)
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </section>

      {activeJob ? (
        <>
          <PipelineStepper status={activeJob.status} />

          <div className="tabs">
            <button
              type="button"
              className={`tab ${activeTab === "videos" ? "active" : ""}`}
              onClick={() => setActiveTab("videos")}
            >
              Generated Videos &amp; Scripts ({activeJob.outputs.length})
            </button>
            <button
              type="button"
              className={`tab ${activeTab === "kb" ? "active" : ""}`}
              onClick={() => setActiveTab("kb")}
            >
              Knowledge Base ({activeJob.knowledge_base?.items.length ?? 0} items)
            </button>
            <button
              type="button"
              className={`tab ${activeTab === "evaluation" ? "active" : ""}`}
              onClick={() => setActiveTab("evaluation")}
            >
              Evaluation &amp; Uniqueness
            </button>
          </div>

          {activeTab === "videos" && (
            <VideoResultsGrid outputs={activeJob.outputs} onInspect={setInspectOutput} />
          )}

          {activeTab === "kb" && activeJob.knowledge_base && (
            <KnowledgeBaseView kb={activeJob.knowledge_base} />
          )}

          {activeTab === "evaluation" && activeJob.evaluation && (
            <EvaluationDashboard
              evaluation={activeJob.evaluation}
              uniqueness={activeJob.uniqueness_report}
            />
          )}
        </>
      ) : (
        <div className="card" style={{ textAlign: "center", color: "var(--muted)" }}>
          No jobs yet. Click <strong>Generate N Videos</strong> or <strong>Populate Sample Run</strong> to start a dry-run pipeline.
        </div>
      )}

      <QAReportModal output={inspectOutput} onClose={() => setInspectOutput(null)} />
    </div>
  );
}
