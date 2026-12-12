import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api from "../api";
import { useAuth } from "../context/AuthContext";

export default function CareerDetail() {
  const { pathId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [detail, setDetail] = useState(null);
  const [tab, setTab] = useState("overview");

  useEffect(() => {
    api.get(`/careers/${pathId}`).then((res) => setDetail(res.data));
  }, [pathId]);

  if (!detail) {
    return <div className="container">Loading career details...</div>;
  }

  function askAgent() {
    const prompt = encodeURIComponent(`Tell me about becoming a ${detail.path_name} in India.`);
    navigate(user ? `/chat?ask=${prompt}` : "/login");
  }

  return (
    <div className="container">
      <div style={{ marginBottom: "1rem" }}>
        <Link to="/explore" style={{ fontSize: "0.88rem" }}>← Back to Explore</Link>
        <h2 style={{ margin: "0.4rem 0 0.25rem" }}>{detail.path_name}</h2>
        <div style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
          Category: <strong>{detail.category_name}</strong> | Difficulty: <strong>{detail.difficulty}</strong>
        </div>
      </div>

      <div className="tabs">
        {["overview", "skills", "roadmap", "resources", "exams"].map((t) => (
          <button
            key={t}
            type="button"
            className={`tab ${tab === t ? "active" : ""}`}
            onClick={() => setTab(t)}
          >
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      <div className="grid grid-2">
        <div className="card">
          {tab === "overview" && (
            <>
              <h3 style={{ marginTop: 0 }}>What does a {detail.path_name} do?</h3>
              <p>{detail.description}</p>
              <h4>Core Skills</h4>
              <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                {detail.skills.map((s) => (
                  <span key={s.skill_id} className="badge">{s.skill_name}</span>
                ))}
              </div>
            </>
          )}

          {tab === "skills" && (
            <>
              <h3 style={{ marginTop: 0 }}>Required Skills</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {detail.skills.map((s) => (
                  <div key={s.skill_id} style={{ display: "flex", justifyContent: "space-between", padding: "0.5rem", background: "#f8fafc", borderRadius: "8px" }}>
                    <strong>{s.skill_name}</strong>
                    <span className="badge">{s.level}</span>
                  </div>
                ))}
              </div>
            </>
          )}

          {tab === "roadmap" && (
            <>
              <h3 style={{ marginTop: 0 }}>Roadmap Milestones</h3>
              <ol style={{ paddingLeft: "1.2rem" }}>
                {detail.roadmap.map((m) => (
                  <li key={m.milestone_id} style={{ marginBottom: "0.6rem" }}>
                    <strong>{m.milestone_title}</strong> ({m.duration})
                  </li>
                ))}
              </ol>
              {user && (
                <Link to={`/roadmap?path=${detail.path_id}`} className="btn btn-primary btn-sm">
                  Open Personalised Roadmap
                </Link>
              )}
            </>
          )}

          {tab === "resources" && (
            <>
              <h3 style={{ marginTop: 0 }}>Learning Resources</h3>
              <ul style={{ paddingLeft: "1.2rem" }}>
                {detail.resources.map((r) => (
                  <li key={r.resource_id} style={{ marginBottom: "0.55rem" }}>
                    <a href={r.url} target="_blank" rel="noreferrer">
                      {r.title}
                    </a>{" "}
                    <span className="badge">{r.type}</span>
                  </li>
                ))}
              </ul>
            </>
          )}

          {tab === "exams" && (
            <>
              <h3 style={{ marginTop: 0 }}>Related Examinations</h3>
              {detail.exams.map((ex) => (
                <div key={ex.exam_id} style={{ marginBottom: "0.8rem", paddingBottom: "0.6rem", borderBottom: "1px solid var(--border)" }}>
                  <strong>{ex.exam_name}</strong>
                  <div style={{ fontSize: "0.86rem", color: "var(--muted)" }}>Eligibility: {ex.eligibility}</div>
                  <div style={{ fontSize: "0.84rem", color: "var(--muted)" }}>Dates: {ex.important_dates}</div>
                </div>
              ))}
            </>
          )}
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "1rem" }}>
          <div>
            <h3 style={{ marginTop: 0 }}>Quick Facts</h3>
            <ul style={{ paddingLeft: "1.1rem", color: "var(--text)", fontSize: "0.9rem" }}>
              <li><strong>Typical entry:</strong> {detail.typical_entry || "BCA / B.Tech / B.Sc IT"}</li>
              <li><strong>Certifications:</strong> {detail.certifications || "Industry-recognised entry certs"}</li>
              <li><strong>Indicative salary:</strong> {detail.salary_range || "Varies by role"}</li>
              <li><strong>Roadmap:</strong> {detail.roadmap.length} milestones</li>
            </ul>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            <button type="button" className="btn btn-primary" onClick={askAgent}>
              Ask the agent about this path
            </button>
            {user && (
              <Link to={`/roadmap?path=${detail.path_id}`} className="btn btn-outline">
                Track Personalised Roadmap
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
