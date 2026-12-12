import { useEffect, useState } from "react";
import api from "../api";

export default function Analytics() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.get("/admin/stats").then((r) => setStats(r.data));
  }, []);

  if (!stats) return <div className="container">Loading usage analytics...</div>;

  const { daily_queries, quality } = stats;
  const maxDaily = Math.max(...daily_queries.map((d) => d.count), 1);

  return (
    <div className="container">
      <h2 style={{ marginBottom: "0.2rem" }}>Usage Analytics</h2>
      <p style={{ color: "var(--muted)", marginTop: 0 }}>
        Query volume and retrieval quality indicators
      </p>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Daily Chat Queries (Last 7 Days)</h3>
          <div style={{ display: "flex", alignItems: "flex-end", gap: "0.65rem", height: "190px", paddingTop: "1rem" }}>
            {daily_queries.map((d) => (
              <div key={d.date} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", height: "100%", justifyContent: "flex-end" }}>
                <span style={{ fontSize: "0.78rem", color: "var(--muted)" }}>{d.count}</span>
                <div
                  style={{
                    width: "100%",
                    maxWidth: "36px",
                    height: `${Math.max(10, Math.round((d.count / maxDaily) * 130))}px`,
                    background: "#6366f1",
                    borderRadius: "6px 6px 0 0",
                    marginTop: "0.25rem",
                  }}
                />
                <span style={{ fontSize: "0.72rem", marginTop: "0.35rem" }}>{d.date}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Retrieval Quality</h3>
          <div style={{ marginTop: "1rem" }}>
            <div className="bar-row" style={{ gridTemplateColumns: "160px 1fr 52px" }}>
              <span>Answered with sources</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${quality.answered_with_sources_pct}%` }} />
              </div>
              <strong>{quality.answered_with_sources_pct}%</strong>
            </div>

            <div className="bar-row" style={{ gridTemplateColumns: "160px 1fr 52px" }}>
              <span>Fallback (not enough info)</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${quality.fallback_pct}%`, background: "#f59e0b" }} />
              </div>
              <strong>{quality.fallback_pct}%</strong>
            </div>

            <div className="bar-row" style={{ gridTemplateColumns: "160px 1fr 52px" }}>
              <span>Thumbs-up feedback</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${quality.thumbs_up_pct}%`, background: "#16a34a" }} />
              </div>
              <strong>{quality.thumbs_up_pct}%</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
