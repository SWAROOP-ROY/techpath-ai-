import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import api from "../api";
import { useAuth } from "../context/AuthContext";

export default function Roadmap() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const [careers, setCareers] = useState([]);
  const [selectedId, setSelectedId] = useState(params.get("path") || "");
  const [roadmapData, setRoadmapData] = useState(null);
  const [openStepId, setOpenStepId] = useState(null);
  const [filter, setFilter] = useState("all"); // all | remaining | completed
  const [updatingSkill, setUpdatingSkill] = useState(false);

  useEffect(() => {
    api.get("/careers").then((res) => {
      setCareers(res.data);
      if (!selectedId && res.data.length > 0) {
        setSelectedId(res.data[0].path_id);
      }
    });
  }, []);

  async function loadRoadmap(pid) {
    if (!pid) return;
    const { data } = await api.get(`/roadmap/${pid}`);
    setRoadmapData(data);
  }

  useEffect(() => {
    loadRoadmap(selectedId);
  }, [selectedId]);

  async function toggleMilestone(milestoneId, currentDone) {
    const { data } = await api.post(`/roadmap/${selectedId}/progress`, {
      milestone_id: milestoneId,
      done: !currentDone,
    });
    setRoadmapData(data);
  }

  async function toggleKnownSkill(skillName) {
    if (updatingSkill) return;
    setUpdatingSkill(true);
    try {
      const current = user?.known_skills || [];
      const exists = current.some((s) => s.toLowerCase() === skillName.toLowerCase());
      const updated = exists
        ? current.filter((s) => s.toLowerCase() !== skillName.toLowerCase())
        : [...current, skillName];
      await api.patch("/auth/me", { known_skills: updated });
      await refreshUser();
      await loadRoadmap(selectedId);
    } finally {
      setUpdatingSkill(false);
    }
  }

  const knownLower = new Set((user?.known_skills || []).map((s) => s.toLowerCase()));
  const visibleMilestones = (roadmapData?.milestones || []).filter((m) => {
    if (filter === "completed") return m.done;
    if (filter === "remaining") return !m.done;
    return true;
  });

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>
            Your Roadmap{roadmapData?.path ? `: ${roadmapData.path.path_name}` : ""}
          </h2>
          <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.88rem" }}>
            Click any step to expand details, or toggle skills you already know below
          </p>
        </div>

        <select
          style={{ maxWidth: "300px" }}
          value={selectedId}
          onChange={(e) => {
            setSelectedId(e.target.value);
            setOpenStepId(null);
            setParams({ path: e.target.value });
          }}
        >
          {careers.map((c) => (
            <option key={c.path_id} value={c.path_id}>
              {c.path_name}
            </option>
          ))}
        </select>
      </div>

      {!roadmapData ? (
        <div className="card">Loading personalised roadmap...</div>
      ) : (
        <>
          <div className="card" style={{ marginBottom: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem", flexWrap: "wrap", gap: "0.5rem" }}>
              <strong>Overall Progress ({roadmapData.milestones.filter((m) => m.done).length}/{roadmapData.milestones.length} steps)</strong>
              <span className="badge">{roadmapData.progress_pct}%</span>
            </div>
            <div className="bar-track" style={{ marginBottom: "0.85rem" }}>
              <div className="bar-fill" style={{ width: `${roadmapData.progress_pct}%` }} />
            </div>

            {roadmapData.progress_pct === 100 && (
              <div className="alert alert-success" style={{ marginBottom: "0.75rem" }}>
                Roadmap completed! Ask the TechPath Agent about interview prep or portfolio projects next.
              </div>
            )}

            <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
              {[
                ["all", "All Steps"],
                ["remaining", "Remaining"],
                ["completed", "Completed"],
              ].map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  className={`chip ${filter === key ? "active" : ""}`}
                  onClick={() => setFilter(key)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="card" style={{ marginBottom: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.4rem", marginBottom: "0.5rem" }}>
              <strong>Skills You Already Know</strong>
              <span style={{ fontSize: "0.8rem", color: "var(--muted)" }}>
                Click to mark known &amp; update prerequisites automatically
              </span>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
              {roadmapData.skills.map((s) => {
                const isKnown = knownLower.has(s.skill_name.toLowerCase());
                return (
                  <button
                    key={s.skill_id}
                    type="button"
                    className={`chip ${isKnown ? "active" : ""}`}
                    disabled={updatingSkill}
                    onClick={() => toggleKnownSkill(s.skill_name)}
                  >
                    {isKnown ? "✓ " : "+ "}
                    {s.skill_name}
                  </button>
                );
              })}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", marginBottom: "1.5rem" }}>
            {visibleMilestones.length === 0 ? (
              <div className="card" style={{ color: "var(--muted)" }}>
                No steps in this filter view.
              </div>
            ) : (
              visibleMilestones.map((m, idx) => {
                const isOpen = openStepId === m.milestone_id;
                return (
                  <div
                    key={m.milestone_id}
                    className={`step-card ${m.done ? "done" : ""}`}
                    style={{ flexDirection: "column", cursor: "pointer" }}
                    onClick={() => setOpenStepId(isOpen ? null : m.milestone_id)}
                  >
                    <div style={{ width: "100%", display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "0.75rem" }}>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                          <span className="badge">{m.done ? `✓ Step ${idx + 1}` : `Step ${idx + 1}`}</span>
                          <strong>{m.title}</strong>
                          <span style={{ color: "var(--muted)", fontSize: "0.84rem" }}>({m.duration})</span>
                          {m.is_foundation && <span className="badge badge-warn">12th Foundation</span>}
                          <span style={{ fontSize: "0.78rem", color: "var(--primary-dark)", fontWeight: 700 }}>
                            {isOpen ? "▲ Hide details" : "▼ Open step"}
                          </span>
                        </div>
                        {m.missing?.length > 0 && (
                          <div style={{ marginTop: "0.35rem", fontSize: "0.82rem", color: "#9a3412" }}>
                            Prerequisites to learn first: {m.missing.join(", ")}
                          </div>
                        )}
                      </div>

                      <label
                        style={{ display: "flex", alignItems: "center", gap: "0.4rem", cursor: "pointer", whiteSpace: "nowrap" }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="checkbox"
                          style={{ width: "auto" }}
                          checked={m.done}
                          onChange={() => toggleMilestone(m.milestone_id, m.done)}
                        />
                        {m.done ? "Completed" : "Mark done"}
                      </label>
                    </div>

                    {isOpen && (
                      <div
                        style={{
                          width: "100%",
                          marginTop: "0.75rem",
                          paddingTop: "0.75rem",
                          borderTop: "1px solid var(--border)",
                          fontSize: "0.88rem",
                        }}
                        onClick={(e) => e.stopPropagation()}
                      >
                        <p style={{ margin: "0 0 0.5rem" }}>
                          <strong>Goal:</strong> Complete <em>{m.title}</em> in approximately{" "}
                          <strong>{m.duration}</strong> for your{" "}
                          <strong>{roadmapData.path?.path_name}</strong> track.
                        </p>

                        {m.prerequisites?.length > 0 ? (
                          <p style={{ margin: "0 0 0.5rem" }}>
                            <strong>Prerequisites:</strong> {m.prerequisites.join(", ")}
                            {m.missing?.length === 0 && (
                              <span className="badge badge-ok" style={{ marginLeft: "0.5rem" }}>
                                All prerequisites met
                              </span>
                            )}
                          </p>
                        ) : (
                          <p style={{ margin: "0 0 0.5rem", color: "var(--muted)" }}>
                            <strong>Prerequisites:</strong> None — you can start this step right away.
                          </p>
                        )}

                        {roadmapData.resources?.length > 0 && (
                          <div style={{ marginBottom: "0.65rem" }}>
                            <strong>Suggested resources:</strong>
                            <ul style={{ margin: "0.25rem 0 0 1.2rem" }}>
                              {roadmapData.resources.slice(0, 3).map((r) => (
                                <li key={r.resource_id}>
                                  <a href={r.url} target="_blank" rel="noreferrer">{r.title}</a>{" "}
                                  <span className="badge">{r.type}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}

                        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() =>
                              navigate(
                                `/chat?ask=${encodeURIComponent(
                                  `How should I study "${m.title}" for ${roadmapData.path?.path_name || "this IT career"}?`
                                )}`
                              )
                            }
                          >
                            Ask Agent about this step
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => toggleMilestone(m.milestone_id, m.done)}
                          >
                            {m.done ? "Mark as Pending" : "Mark Step Completed"}
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>

          <div className="grid grid-2">
            <div className="card">
              <h3 style={{ marginTop: 0 }}>Recommended Skills</h3>
              <ul style={{ paddingLeft: "1.2rem" }}>
                {roadmapData.skills.map((s) => (
                  <li key={s.skill_id} style={{ marginBottom: "0.35rem" }}>
                    {s.skill_name} <span className="badge">{s.level}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0 }}>Resources &amp; Exams</h3>
              <ul style={{ paddingLeft: "1.2rem" }}>
                {roadmapData.resources.map((r) => (
                  <li key={r.resource_id} style={{ marginBottom: "0.4rem" }}>
                    <a href={r.url} target="_blank" rel="noreferrer">{r.title}</a> ({r.type})
                  </li>
                ))}
                {roadmapData.exams.map((ex) => (
                  <li key={ex.exam_id} style={{ marginBottom: "0.4rem" }}>
                    <strong>{ex.exam_name}</strong> — {ex.eligibility}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
