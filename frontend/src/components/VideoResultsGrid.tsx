import type { DeliveredVideoOutput } from "../types/pipeline";
import { mediaAbsoluteUrl } from "../api/client";

export function VideoResultsGrid({
  outputs,
  onInspect
}: {
  outputs: DeliveredVideoOutput[];
  onInspect: (output: DeliveredVideoOutput) => void;
}) {
  return (
    <div className="grid-3">
      {outputs.map((out) => (
        <article key={out.video_id} className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span className="badge">{out.video_id}</span>
            <span
              className="badge"
              style={{
                color: out.qa_report.overall_passed ? "#34d399" : "#f87171",
                borderColor: out.qa_report.overall_passed
                  ? "rgba(16,185,129,0.4)"
                  : "rgba(239,68,68,0.4)"
              }}
            >
              {out.qa_report.overall_passed ? "QA PASSED" : "QA FAILED"}
            </span>
          </div>

          <h3 style={{ margin: 0, fontSize: 16 }}>{out.concept.title}</h3>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            <span className="badge">POV: {out.concept.pov}</span>
            <span className="badge">{out.concept.video_type}</span>
            <span className="badge">{out.artifact.duration_seconds}s</span>
          </div>

          <video controls preload="metadata" src={mediaAbsoluteUrl(out.artifact.media_url)} />

          <p style={{ margin: 0, fontSize: 13, color: "var(--muted)" }}>
            <strong>Core Message:</strong> {out.concept.core_message}
          </p>

          <div
            style={{
              background: "var(--surface-2)",
              padding: 10,
              borderRadius: 8,
              fontSize: 13
            }}
          >
            <strong>Script ({out.script.word_count} words):</strong>
            <p style={{ margin: "6px 0 0", color: "var(--muted)" }}>{out.script.full_narration}</p>
          </div>

          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => onInspect(out)}
            style={{ marginTop: "auto" }}
          >
            Inspect Scenes, Evidence &amp; QA
          </button>
        </article>
      ))}
    </div>
  );
}
