import { useEffect, useRef, useState } from "react";
import {
  fetchHealth,
  fetchJobDetail,
  fetchSamples,
  populateSampleJob,
  runSampleJob,
  uploadAndRunJob
} from "./api/client";
import { EvaluationDashboard } from "./components/EvaluationDashboard";
import { HistorySidebar } from "./components/HistorySidebar";
import { KnowledgeBaseView } from "./components/KnowledgeBaseView";
import { PipelineStepper } from "./components/PipelineStepper";
import { QAReportModal } from "./components/QAReportModal";
import { VideoResultsGrid } from "./components/VideoResultsGrid";
import {
  clearHistoryStorage,
  loadHistory,
  removeHistoryEntry,
  upsertHistoryEntry
} from "./storage/history";
import type {
  ChatHistoryEntry,
  DeliveredVideoOutput,
  HealthResponse,
  JobRecord,
  SampleVideoInfo
} from "./types/pipeline";

type Tab = "videos" | "kb" | "evaluation";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [samples, setSamples] = useState<SampleVideoInfo[]>([]);
  const [history, setHistory] = useState<ChatHistoryEntry[]>(() => loadHistory());
  const [activeEntryId, setActiveEntryId] = useState<string | null>(() => {
    const initial = loadHistory();
    return initial.length > 0 ? initial[0].id : null;
  });

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedSample, setSelectedSample] = useState("ai_agents_in_production_keynote.mp4");
  const [requestedCount, setRequestedCount] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("videos");
  const [inspectOutput, setInspectOutput] = useState<DeliveredVideoOutput | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const activeEntry = history.find((e) => e.id === activeEntryId) ?? null;
  const activeJob: JobRecord | null = activeEntry?.job ?? null;
  const isLiveMode = health ? !health.dry_run : false;
  const isTerminalStatus = (status: string) =>
    status === "completed" || status === "partial_completed" || status === "failed";

  useEffect(() => {
    Promise.all([fetchHealth(), fetchSamples()])
      .then(([h, s]) => {
        setHealth(h);
        setSamples(s);
        if (s.length > 0) setSelectedSample(s[0].filename);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to connect to backend"));
  }, []);

  useEffect(() => {
    if (!activeEntry || !activeJob || isTerminalStatus(activeJob.status)) {
      return;
    }
    const timer = window.setInterval(async () => {
      try {
        const updated = await fetchJobDetail(activeJob.job_id);
        setHistory((prev) =>
          upsertHistoryEntry(prev, {
            ...activeEntry,
            status: updated.status,
            job: updated
          })
        );
        if (isTerminalStatus(updated.status)) {
          setLoading(false);
        }
      } catch {
        // Keep polling on transient network hiccups
      }
    }, 2000);
    return () => window.clearInterval(timer);
  }, [activeEntry?.id, activeJob?.job_id, activeJob?.status]);

  const recordRunInHistory = (
    entryId: string,
    title: string,
    sourceFilename: string,
    inputType: "upload" | "sample",
    count: number,
    job: JobRecord | null,
    status: string,
    fileSizeBytes?: number
  ) => {
    const entry: ChatHistoryEntry = {
      id: entryId,
      title,
      sourceFilename,
      inputType,
      fileSizeBytes,
      requestedCount: count,
      createdAt: job?.created_at ?? new Date().toISOString(),
      status,
      job
    };
    setHistory((prev) => upsertHistoryEntry(prev, entry));
    setActiveEntryId(entryId);
  };

  const handleRunPipeline = async () => {
    setLoading(true);
    setError(null);
    const tempId = `hist-${Date.now()}`;
    const isUpload = selectedFile !== null;
    const filename = selectedFile ? selectedFile.name : selectedSample;
    const title = selectedFile
      ? selectedFile.name
      : samples.find((s) => s.filename === selectedSample)?.title ?? selectedSample;

    // Immediately save user input to frontend history like a chatbot message
    recordRunInHistory(
      tempId,
      title,
      filename,
      isUpload ? "upload" : "sample",
      requestedCount,
      null,
      "running",
      selectedFile?.size
    );

    try {
      const job = selectedFile
        ? await uploadAndRunJob(selectedFile, requestedCount, 30)
        : await runSampleJob(selectedSample, requestedCount, 30);

      recordRunInHistory(
        tempId,
        title,
        filename,
        isUpload ? "upload" : "sample",
        requestedCount,
        job,
        job.status,
        selectedFile?.size
      );
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (isTerminalStatus(job.status)) {
        setLoading(false);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Pipeline execution failed";
      setError(msg);
      recordRunInHistory(
        tempId,
        title,
        filename,
        isUpload ? "upload" : "sample",
        requestedCount,
        null,
        "failed",
        selectedFile?.size
      );
      setLoading(false);
    }
  };

  const handlePopulateSample = async () => {
    setLoading(true);
    setError(null);
    const tempId = `hist-${Date.now()}`;
    try {
      const job = await populateSampleJob(requestedCount);
      recordRunInHistory(
        tempId,
        "Sample: AI Agents in Production",
        "ai_agents_in_production_keynote.mp4",
        "sample",
        requestedCount,
        job,
        job.status
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to populate sample");
    } finally {
      setLoading(false);
    }
  };

  const handleNewChat = () => {
    setActiveEntryId(null);
    setSelectedFile(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDeleteEntry = (id: string) => {
    setHistory((prev) => {
      const next = removeHistoryEntry(prev, id);
      if (activeEntryId === id) {
        setActiveEntryId(next.length > 0 ? next[0].id : null);
      }
      return next;
    });
  };

  const handleClearAll = () => {
    setHistory(clearHistoryStorage());
    setActiveEntryId(null);
  };

  return (
    <div className="app-shell">
      <HistorySidebar
        entries={history}
        activeId={activeEntryId}
        onSelect={(entry) => {
          setActiveEntryId(entry.id);
          setError(null);
        }}
        onNewChat={handleNewChat}
        onDelete={handleDeleteEntry}
        onClearAll={handleClearAll}
      />

      <main className="container">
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
            <div style={{ flex: "1 1 240px" }}>
              <label htmlFor="file-upload" style={{ display: "block", fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
                Upload Video / Audio / Transcript
              </label>
              <input
                ref={fileInputRef}
                id="file-upload"
                type="file"
                accept=".mp4,.mov,.mkv,.webm,.avi,.mp3,.wav,.txt,.md"
                className="input"
                style={{ width: "100%" }}
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              />
            </div>

            {!isLiveMode && samples.length > 0 && (
              <div style={{ flex: "1 1 240px" }}>
                <label htmlFor="sample-select" style={{ display: "block", fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
                  Or Select Sample Source
                </label>
                <select
                  id="sample-select"
                  className="select"
                  style={{ width: "100%" }}
                  disabled={selectedFile !== null}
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
            )}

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

            <button
              type="button"
              className="btn"
              disabled={loading || (isLiveMode && selectedFile === null)}
              onClick={handleRunPipeline}
            >
              {loading ? "Running Pipeline..." : selectedFile ? "Upload & Generate" : "Generate N Videos"}
            </button>

            {!isLiveMode && (
              <button
                type="button"
                className="btn btn-secondary"
                disabled={loading}
                onClick={handlePopulateSample}
              >
                Populate Sample Run
              </button>
            )}
          </div>
        </section>

        {activeEntry && (
          <div className="chat-prompt-bubble">
            <div>
              <strong>Input:</strong> {activeEntry.sourceFilename}{" "}
              <span style={{ color: "var(--muted)", fontSize: 13 }}>
                ({activeEntry.inputType === "upload" ? "Uploaded file" : "Sample"} &rarr; {activeEntry.requestedCount} short-form videos)
              </span>
            </div>
            <span className="badge">Session: {activeEntry.id}</span>
          </div>
        )}

        {activeJob ? (
          <>
            <PipelineStepper status={activeJob.status} errorMessage={activeJob.error_message} />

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
            {activeEntry?.status === "running"
              ? "Analyzing video and generating N short-form scripts & videos..."
              : "Upload a video/transcript or pick a sample above. Every submission is saved in the History sidebar."}
          </div>
        )}

        <QAReportModal output={inspectOutput} onClose={() => setInspectOutput(null)} />
      </main>
    </div>
  );
}
