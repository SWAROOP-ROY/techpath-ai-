export default function SourceList({ sources }) {
  if (!sources || sources.length === 0) {
    return (
      <p style={{ color: "var(--muted)", fontSize: "0.85rem" }}>
        Sources cited in the agent&apos;s answer will appear here for verification.
      </p>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
      {sources.map((s, idx) => (
        <div
          key={`${s.chunk_id || idx}-${idx}`}
          style={{
            background: "#f8fafc",
            border: "1px solid var(--border)",
            borderRadius: "8px",
            padding: "0.65rem 0.75rem",
            fontSize: "0.83rem",
          }}
        >
          <div style={{ fontWeight: 700, color: "#1e1b4b" }}>
            [{s.n}] {s.title}
          </div>
          <div style={{ color: "var(--muted)", marginTop: "0.15rem" }}>
            {s.category ? `${s.category} • ` : ""}
            {s.section || "section"}
          </div>
        </div>
      ))}
    </div>
  );
}
