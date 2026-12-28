import type { ChatHistoryEntry } from "../types/pipeline";

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  } catch {
    return iso;
  }
}

export function HistorySidebar({
  entries,
  activeId,
  onSelect,
  onNewChat,
  onDelete,
  onClearAll
}: {
  entries: ChatHistoryEntry[];
  activeId: string | null;
  onSelect: (entry: ChatHistoryEntry) => void;
  onNewChat: () => void;
  onDelete: (id: string) => void;
  onClearAll: () => void;
}) {
  return (
    <aside className="sidebar" aria-label="Upload and Repurposing History">
      <div className="sidebar-header">
        <div>
          <strong style={{ fontSize: 15 }}>History</strong>
          <div style={{ fontSize: 12, color: "var(--muted)" }}>
            {entries.length} {entries.length === 1 ? "session" : "sessions"} saved locally
          </div>
        </div>
        <button type="button" className="btn" style={{ padding: "7px 12px", fontSize: 13 }} onClick={onNewChat}>
          + New
        </button>
      </div>

      <div className="sidebar-list">
        {entries.length === 0 ? (
          <div style={{ padding: 16, fontSize: 13, color: "var(--muted)", textAlign: "center" }}>
            Your uploaded inputs and generated video sessions will appear here like a chat history.
          </div>
        ) : (
          entries.map((entry) => {
            const isActive = entry.id === activeId;
            return (
              <div
                key={entry.id}
                className={`history-item ${isActive ? "active" : ""}`}
              >
                <button
                  type="button"
                  className="history-item-btn"
                  onClick={() => onSelect(entry)}
                >
                  <div className="history-title">{entry.title}</div>
                  <div className="history-meta">
                    <span>{entry.inputType === "upload" ? "Upload" : "Sample"}</span>
                    <span>&bull;</span>
                    <span>{entry.requestedCount} videos</span>
                    <span>&bull;</span>
                    <span>{formatTime(entry.createdAt)}</span>
                  </div>
                  <div style={{ marginTop: 4 }}>
                    <span
                      className="badge"
                      style={{
                        fontSize: 11,
                        padding: "2px 8px",
                        color:
                          entry.status === "completed"
                            ? "#34d399"
                            : entry.status === "failed"
                            ? "#f87171"
                            : "#fbbf24"
                      }}
                    >
                      {entry.status}
                    </span>
                  </div>
                </button>
                <button
                  type="button"
                  className="history-delete-btn"
                  aria-label={`Delete ${entry.title}`}
                  title="Remove from history"
                  onClick={() => onDelete(entry.id)}
                >
                  &times;
                </button>
              </div>
            );
          })
        )}
      </div>

      {entries.length > 0 && (
        <div className="sidebar-footer">
          <button
            type="button"
            className="btn btn-secondary"
            style={{ width: "100%", fontSize: 12, padding: "7px 10px" }}
            onClick={onClearAll}
          >
            Clear Local History
          </button>
        </div>
      )}
    </aside>
  );
}
