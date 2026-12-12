import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";
import { useAuth } from "../context/AuthContext";

const ACTION_TILES = [
  {
    to: "/assessment",
    title: "RIASEC Career Assessment",
    subtitle: "15 quick questions to match your personality to IT roles",
    badge: "5 mins",
    accent: "#0d9488",
  },
  {
    to: "/chat",
    title: "Ask TechPath AI Agent",
    subtitle: "Get flowcharts, pro tips, and grounded career answers",
    badge: "AI Mentor",
    accent: "#f97316",
  },
  {
    to: "/roadmap",
    title: "Personalised Roadmap",
    subtitle: "Track milestones, skills, and entrance exam prep",
    badge: "Tracker",
    accent: "#0284c7",
  },
  {
    to: "/explore",
    title: "Browse IT Career Paths",
    subtitle: "Compare salaries, certifications, and difficulty",
    badge: "Catalog",
    accent: "#059669",
  },
];

export default function Dashboard() {
  const { user } = useAuth();
  const [history, setHistory] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [roadmapSummary, setRoadmapSummary] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [careers, setCareers] = useState([]);

  useEffect(() => {
    api.get("/assessments/history").then((r) => setHistory(r.data)).catch(() => {});
    api.get("/chat/sessions").then((r) => setSessions(r.data)).catch(() => {});
    api.get("/roadmap/my/summary").then((r) => setRoadmapSummary(r.data)).catch(() => {});
    api.get("/notifications").then((r) => setNotifications(r.data)).catch(() => {});
    api.get("/careers").then((r) => setCareers(r.data)).catch(() => {});
  }, []);

  const latest = history[0];
  const topMatch = latest?.top_matches?.[0];

  return (
    <div className="container">
      {/* Vibrant Hero Banner */}
      <section className="hero" style={{ padding: "1.65rem 1.75rem", marginBottom: "1.35rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <span className="badge" style={{ background: "rgba(255,255,255,0.18)", color: "#ccfbf1", marginBottom: "0.55rem" }}>
              {user?.class_std || "Student"} • Career Hub
            </span>
            <h1 style={{ margin: "0 0 0.3rem", fontSize: "clamp(1.35rem, 2.6vw, 1.85rem)" }}>
              Welcome back, {user?.name}
            </h1>
            <p style={{ margin: 0, maxWidth: "560px", fontSize: "0.93rem" }}>
              {topMatch
                ? `Your top RIASEC career match is ${topMatch.name} (${topMatch.score}%). Keep progressing on your roadmap or chat with the AI mentor.`
                : "Start with the 15-question RIASEC assessment to unlock your top 3 IT career matches and personalised roadmap."}
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            <Link to="/assessment" className="btn btn-accent">
              {latest ? "Retake Assessment" : "Start Assessment"}
            </Link>
            <Link to="/chat" className="btn btn-outline" style={{ background: "rgba(255,255,255,0.95)" }}>
              Chat with AI
            </Link>
          </div>
        </div>
      </section>

      {/* Colorful KPI Stat Cards */}
      <div className="grid grid-4" style={{ marginBottom: "1.35rem" }}>
        <Link to="/assessment" className="stat-card card-interactive" style={{ color: "inherit", borderTopColor: "#0d9488" }}>
          <div className="stat-value" style={{ color: "#0d9488" }}>
            {topMatch ? `${topMatch.score}%` : "New"}
          </div>
          <div className="stat-label">
            {topMatch ? topMatch.name : "Take RIASEC Assessment"}
          </div>
        </Link>

        <Link to="/chat" className="stat-card card-interactive" style={{ color: "inherit", borderTopColor: "#f97316" }}>
          <div className="stat-value" style={{ color: "#ea580c" }}>{sessions.length}</div>
          <div className="stat-label">Saved Chat Sessions</div>
        </Link>

        <Link
          to={roadmapSummary?.active_path_id ? `/roadmap?path=${roadmapSummary.active_path_id}` : "/roadmap"}
          className="stat-card card-interactive"
          style={{ color: "inherit", borderTopColor: "#0284c7" }}
        >
          <div className="stat-value" style={{ color: "#0284c7" }}>
            {roadmapSummary ? `${roadmapSummary.progress_pct}%` : "0%"}
          </div>
          <div className="stat-label">
            {roadmapSummary?.path_name ? `Roadmap: ${roadmapSummary.path_name}` : "Roadmap Progress"}
          </div>
        </Link>

        <div className="stat-card" style={{ borderTopColor: "#059669" }}>
          <div className="stat-value" style={{ color: "#059669" }}>{notifications.length}</div>
          <div className="stat-label">Announcements</div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-2" style={{ marginBottom: "1.35rem" }}>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
            <h3 style={{ margin: 0 }}>Top Recommended Paths</h3>
            <Link to="/explore" style={{ fontSize: "0.84rem", fontWeight: 600 }}>View all →</Link>
          </div>

          {latest?.top_matches?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
              {latest.top_matches.map((m, idx) => (
                <Link
                  key={m.path_id}
                  to={`/roadmap?path=${m.path_id}`}
                  className="card-interactive"
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "0.8rem 0.95rem",
                    background: idx === 0 ? "#f0fdfa" : "#f8fafc",
                    border: idx === 0 ? "1px solid #99f6e4" : "1px solid var(--border)",
                    borderRadius: "10px",
                    color: "var(--text)",
                  }}
                >
                  <div>
                    <strong>#{idx + 1} {m.name}</strong>
                    <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>{m.reason}</div>
                  </div>
                  <span className="badge">{m.score}%</span>
                </Link>
              ))}
            </div>
          ) : (
            <div>
              <div className="alert alert-info" style={{ marginBottom: "0.75rem" }}>
                Complete the 15-question RIASEC quiz to rank these IT paths by your personal interests:
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {careers.slice(0, 3).map((c) => (
                  <Link
                    key={c.path_id}
                    to={`/careers/${c.path_id}`}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "0.65rem 0.85rem",
                      background: "#f8fafc",
                      border: "1px solid var(--border)",
                      borderRadius: "8px",
                      color: "var(--text)",
                    }}
                  >
                    <div>
                      <strong>{c.path_name}</strong>
                      <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>{c.salary_range}</div>
                    </div>
                    <span className="badge">{c.category_name}</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0, marginBottom: "0.75rem" }}>Quick Actions</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
            {ACTION_TILES.map((tile) => (
              <Link
                key={tile.to}
                to={tile.to}
                className="card-interactive"
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "0.75rem 0.9rem",
                  borderRadius: "10px",
                  border: "1px solid var(--border)",
                  borderLeft: `4px solid ${tile.accent}`,
                  background: "#fff",
                  color: "var(--text)",
                }}
              >
                <div>
                  <strong style={{ fontSize: "0.94rem" }}>{tile.title}</strong>
                  <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>{tile.subtitle}</div>
                </div>
                <span className="badge" style={{ background: "#f1f5f9", color: tile.accent }}>
                  {tile.badge} →
                </span>
              </Link>
            ))}
          </div>
        </div>
      </div>

      {notifications.length > 0 && (
        <div className="card" style={{ borderLeft: "4px solid var(--accent)" }}>
          <h3 style={{ marginTop: 0, marginBottom: "0.65rem" }}>Announcements</h3>
          {notifications.map((n) => (
            <div key={n.notification_id} style={{ padding: "0.6rem 0", borderBottom: "1px solid var(--border)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", flexWrap: "wrap" }}>
                <strong>{n.title}</strong>
                <span className="badge badge-warn">{n.created_at?.slice(0, 10)}</span>
              </div>
              <p style={{ margin: "0.25rem 0 0", color: "var(--muted)", fontSize: "0.88rem" }}>
                {n.message}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
