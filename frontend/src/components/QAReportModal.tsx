import { useEffect, useId, useRef } from "react";
import type { DeliveredVideoOutput } from "../types/pipeline";

export function QAReportModal({
  output,
  onClose
}: {
  output: DeliveredVideoOutput | null;
  onClose: () => void;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (output && !dialog.open) {
      dialog.showModal();
    } else if (!output && dialog.open) {
      dialog.close();
    }
  }, [output]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    const handleClose = () => {
      dialog.returnValue = "";
      onClose();
    };
    dialog.addEventListener("close", handleClose);

    // Fallback for browsers without native `closedby="any"` support
    let cleanupFallback: (() => void) | undefined;
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e: PointerEvent) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      const onDown = (e: PointerEvent) => {
        pressedOutside = outside(e);
      };
      const onUp = (e: PointerEvent) => {
        if (pressedOutside && outside(e)) dialog.close();
      };
      dialog.addEventListener("pointerdown", onDown);
      dialog.addEventListener("pointerup", onUp);
      cleanupFallback = () => {
        dialog.removeEventListener("pointerdown", onDown);
        dialog.removeEventListener("pointerup", onUp);
      };
    }

    return () => {
      dialog.removeEventListener("close", handleClose);
      cleanupFallback?.();
    };
  }, [onClose]);

  return (
    <dialog
      ref={dialogRef}
      className="qa-dialog"
      aria-labelledby={titleId}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      {output && (
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
            <h1 id={titleId} style={{ margin: 0, fontSize: 18 }}>
              {output.video_id}: {output.concept.title}
            </h1>
            <form method="dialog">
              <button type="submit" className="btn btn-secondary">
                Close
              </button>
            </form>
          </div>

          <h4>Timed Scene Plan ({output.script.scenes.length} scenes)</h4>
          <div style={{ display: "grid", gap: 8 }}>
            {output.script.scenes.map((s) => (
              <div key={s.scene_number} className="metric-box">
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  Scene {s.scene_number} ({s.purpose}) • {s.start_seconds}s – {s.end_seconds}s
                </div>
                <div style={{ fontSize: 14, marginTop: 4 }}>{s.narration_text}</div>
                <div style={{ fontSize: 12, color: "#a5b4fc", marginTop: 4 }}>
                  Visual: {s.visual_requirement}
                </div>
              </div>
            ))}
          </div>

          <h4>Source Evidence Citations</h4>
          <ul style={{ fontSize: 13, color: "var(--muted)" }}>
            {output.script.source_citations.map((ev) => (
              <li key={ev.item_id}>
                [{ev.segment_id} @ {ev.start_seconds}s–{ev.end_seconds}s] ({ev.speaker}):{" "}
                {ev.quote_or_claim}
              </li>
            ))}
          </ul>

          <h4>QA Checks (Fidelity: {output.qa_report.fidelity_score}, Media: {output.qa_report.media_quality_score})</h4>
          <div style={{ display: "grid", gap: 8 }}>
            {output.qa_report.checks.map((chk) => (
              <div key={chk.area} className="metric-box">
                <strong>{chk.passed ? "✓" : "✗"} {chk.area}</strong> ({chk.score})
                <div style={{ fontSize: 13, color: "var(--muted)" }}>{chk.details}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </dialog>
  );
}
