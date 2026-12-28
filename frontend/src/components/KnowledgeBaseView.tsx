import type { SourceKnowledgeModel } from "../types/pipeline";

export function KnowledgeBaseView({ kb }: { kb: SourceKnowledgeModel }) {
  return (
    <div>
      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Hierarchical Topics ({kb.topics.length})</h3>
          {kb.topics.map((t) => (
            <div key={t.topic_id} style={{ marginBottom: 12 }}>
              <strong>{t.name}</strong>
              <p style={{ margin: "4px 0", color: "var(--muted)", fontSize: 13 }}>{t.description}</p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {t.subtopics.map((sub) => (
                  <span key={sub} className="badge">
                    {sub}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Speakers & Perspectives ({kb.speakers.length})</h3>
          {kb.speakers.map((s) => (
            <div key={s.speaker_id} style={{ marginBottom: 14 }}>
              <strong>{s.name}</strong>{" "}
              <span style={{ color: "var(--muted)", fontSize: 13 }}>({s.role_or_stance})</span>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
                {s.key_themes.map((th) => (
                  <span key={th} className="badge">
                    {th}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Grounded Knowledge Items ({kb.items.length})</h3>
        <div style={{ display: "grid", gap: 10 }}>
          {kb.items.map((item) => (
            <div
              key={item.item_id}
              style={{
                padding: 12,
                borderRadius: 8,
                background: "var(--surface-2)",
                border: "1px solid var(--border)"
              }}
            >
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 6 }}>
                <span className="badge">{item.item_type.toUpperCase()}</span>
                <span className="badge">
                  {item.start_seconds.toFixed(0)}s – {item.end_seconds.toFixed(0)}s
                </span>
                <span className="badge">{item.speaker}</span>
                <span className="badge">{item.topic}</span>
              </div>
              <div>{item.content}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
