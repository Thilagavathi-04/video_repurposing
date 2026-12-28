import type { EvaluationMetrics, UniquenessValidationReport } from "../types/pipeline";

export function EvaluationDashboard({
  evaluation,
  uniqueness
}: {
  evaluation: EvaluationMetrics;
  uniqueness: UniquenessValidationReport | null;
}) {
  const cards = [
    { label: "Overall Portfolio Score", val: `${(evaluation.overall_score * 100).toFixed(0)}%` },
    { label: "Information Coverage", val: `${(evaluation.information_coverage * 100).toFixed(0)}%` },
    { label: "Content Diversity", val: `${(evaluation.content_diversity * 100).toFixed(0)}%` },
    { label: "Marginal Info Value", val: `${(evaluation.marginal_information_value * 100).toFixed(0)}%` },
    { label: "Factual Fidelity", val: `${(evaluation.factual_fidelity * 100).toFixed(0)}%` },
    { label: "Duration Fit Rate", val: `${(evaluation.duration_fit_rate * 100).toFixed(0)}%` }
  ];

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Portfolio Evaluation &amp; Uniqueness Report</h3>
      <div className="grid-3" style={{ marginBottom: 16 }}>
        {cards.map((c) => (
          <div key={c.label} className="metric-box">
            <div style={{ fontSize: 12, color: "var(--muted)" }}>{c.label}</div>
            <div className="metric-val">{c.val}</div>
          </div>
        ))}
      </div>

      {uniqueness && (
        <div style={{ marginBottom: 12, fontSize: 14 }}>
          <strong>Uniqueness Gate:</strong>{" "}
          {uniqueness.passed ? "PASSED" : "NEEDS REVIEW"} — Approved {uniqueness.approved_count}/
          {uniqueness.requested_count} concepts (Retries: {uniqueness.retries_used}).
          {uniqueness.insufficiency_note && (
            <p style={{ color: "var(--warning)" }}>{uniqueness.insufficiency_note}</p>
          )}
        </div>
      )}

      <ul style={{ margin: 0, paddingLeft: 18, color: "var(--muted)", fontSize: 13 }}>
        {evaluation.notes.map((n, i) => (
          <li key={i}>{n}</li>
        ))}
      </ul>
    </div>
  );
}
