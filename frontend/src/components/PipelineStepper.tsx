const STAGES = [
  { key: "ingesting", label: "1. Video Input" },
  { key: "understanding", label: "2. TwelveLabs Analysis" },
  { key: "planning", label: "3. Knowledge & Planning" },
  { key: "uniqueness_validation", label: "4. Uniqueness Gate" },
  { key: "production", label: "5. Script & Video Gen" },
  { key: "quality_check", label: "6. QA & Delivery" }
];

const STATUS_STAGE_INDEX: Record<string, number> = {
  received: 0,
  ingesting: 0,
  understanding: 1,
  planning: 2,
  uniqueness_validation: 3,
  production: 4,
  quality_check: 5,
  completed: 6,
  partial_completed: 6
};

export function PipelineStepper({
  status,
  errorMessage
}: {
  status: string;
  errorMessage?: string | null;
}) {
  const isCompleted = status === "completed" || status === "partial_completed";
  const isFailed = status === "failed";
  const activeIndex = STATUS_STAGE_INDEX[status] ?? -1;

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <strong>Pipeline Execution Flow</strong>
        <span
          className="badge"
          style={
            isFailed
              ? { borderColor: "var(--danger)", color: "#fca5a5" }
              : !isCompleted
                ? { borderColor: "#60a5fa", color: "#93c5fd" }
                : undefined
          }
        >
          Status: {status.replace(/_/g, " ").toUpperCase()}
        </span>
      </div>
      <div className="stepper">
        {STAGES.map((stage, idx) => {
          const done = isCompleted || (activeIndex > idx);
          const active = !isCompleted && !isFailed && activeIndex === idx;
          return (
            <span
              key={stage.key}
              className={`step-pill ${done ? "done" : ""}`}
              style={
                active
                  ? { borderColor: "#60a5fa", color: "#bfdbfe", background: "rgba(59, 130, 246, 0.15)" }
                  : undefined
              }
            >
              {done ? "✓ " : active ? "⏳ " : ""}
              {stage.label}
            </span>
          );
        })}
      </div>
      {isFailed && errorMessage && (
        <div style={{ marginTop: 10, fontSize: 13, color: "#fca5a5" }}>
          Error: {errorMessage}
        </div>
      )}
    </div>
  );
}
