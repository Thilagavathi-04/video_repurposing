const STAGES = [
  "1. Video Input",
  "2. TwelveLabs Analysis",
  "3. Knowledge Base",
  "4. Gemini Planning (N)",
  "5. Uniqueness Gate",
  "6. Video Generation",
  "7. QA & Delivery"
];

export function PipelineStepper({ status }: { status: string }) {
  const completed = status === "completed" || status === "partial_completed";
  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
        <strong>Pipeline Execution Flow</strong>
        <span className="badge">Status: {status.toUpperCase()}</span>
      </div>
      <div className="stepper">
        {STAGES.map((stage) => (
          <span key={stage} className={`step-pill ${completed ? "done" : ""}`}>
            {completed ? "✓ " : ""}
            {stage}
          </span>
        ))}
      </div>
    </div>
  );
}
