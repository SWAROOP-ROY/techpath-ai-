import { useEffect, useState } from "react";
import api from "../api";

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.get("/admin/stats").then((r) => setStats(r.data));
  }, []);

  if (!stats) return <div className="container">Loading admin dashboard...</div>;

  const { counts, weekly_assessments, top_topics } = stats;
  const maxWeekly = Math.max(...weekly_assessments.map((w) => w.count), 1);

  return (
    <div className="container">
      <h2 style={{ marginBottom: "0.2rem" }}>Admin Dashboard</h2>
      <p style={{ color: "var(--muted)", marginTop: 0 }}>Platform overview</p>

      <div className="grid grid-4" style={{ marginBottom: "1.25rem" }}>
        <div className="stat-card">
          <div className="stat-value">{counts.students}</div>
          <div className="stat-label">Registered students</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{counts.chat_queries}</div>
          <div className="stat-label">Chat queries</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{counts.kb_documents}</div>
          <div className="stat-label">KB documents</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{counts.career_paths}</div>
          <div className="stat-label">Career paths</div>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Assessments Completed per Week</h3>
          <div style={{ display: "flex", alignItems: "flex-end", gap: "0.75rem", height: "180px", paddingTop: "1rem" }}>
            {weekly_assessments.map((w) => (
              <div key={w.label} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", height: "100%", justifyContent: "flex-end" }}>
                <span style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: "0.25rem" }}>
                  {w.count}
                </span>
                <div
                  style={{
                    width: "100%",
                    maxWidth: "42px",
                    height: `${Math.max(12, Math.round((w.count / maxWeekly) * 125))}px`,
                    background: "var(--primary)",
                    borderRadius: "6px 6px 0 0",
                  }}
                />
                <span style={{ fontSize: "0.75rem", marginTop: "0.35rem" }}>{w.label}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Most Asked &amp; Recommended Topics</h3>
          <ol style={{ paddingLeft: "1.25rem", lineHeight: 2 }}>
            {top_topics.map((t) => (
              <li key={t.topic}>
                <strong>{t.topic}</strong>{" "}
                <span style={{ color: "var(--muted)", fontSize: "0.84rem" }}>({t.count})</span>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </div>
  );
}
