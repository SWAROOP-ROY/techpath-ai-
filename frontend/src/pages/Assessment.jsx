import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";

const RIASEC_NAMES = {
  R: "Realistic",
  I: "Investigative",
  A: "Artistic",
  S: "Social",
  E: "Enterprising",
  C: "Conventional",
};

const DRAFT_KEY = "techpath_assessment_draft";

export default function Assessment() {
  const navigate = useNavigate();
  const [assessment, setAssessment] = useState(null);
  const [stage, setStage] = useState("intro"); // intro | questions | result
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState(() => {
    const saved = localStorage.getItem(DRAFT_KEY);
    return saved ? JSON.parse(saved) : {};
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get("/assessments/1").then((r) => setAssessment(r.data));
    api.get("/assessments/history").then((r) => {
      if (r.data?.length && Object.keys(answers).length === 0) {
        setResult(r.data[0]);
      }
    }).catch(() => {});
  }, []);

  useEffect(() => {
    localStorage.setItem(DRAFT_KEY, JSON.stringify(answers));
  }, [answers]);

  if (!assessment) {
    return <div className="container">Loading assessment...</div>;
  }

  const questions = assessment.questions || [];
  const currentQ = questions[idx];
  const total = questions.length;

  function selectOption(code) {
    setAnswers((prev) => ({ ...prev, [idx]: code }));
    setError("");
  }

  async function submit() {
    const ordered = [];
    for (let i = 0; i < total; i += 1) {
      if (!answers[i]) {
        setError(`Please answer question ${i + 1} before submitting.`);
        setIdx(i);
        return;
      }
      ordered.push(answers[i]);
    }
    setSubmitting(true);
    setError("");
    try {
      const { data } = await api.post("/assessments/1/responses", { answers: ordered });
      localStorage.removeItem(DRAFT_KEY);
      setAnswers({});
      setResult(data);
      setStage("result");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not submit assessment.");
    } finally {
      setSubmitting(false);
    }
  }

  if (stage === "intro") {
    return (
      <div className="container" style={{ maxWidth: "640px" }}>
        <div className="card" style={{ textAlign: "center" }}>
          <h2 style={{ marginTop: 0 }}>{assessment.title}</h2>
          <p style={{ color: "var(--muted)" }}>{assessment.description}</p>
          <ul style={{ textAlign: "left", maxWidth: "420px", margin: "1.25rem auto", lineHeight: 1.8 }}>
            <li>{total} questions, takes about 5–8 minutes</li>
            <li>No right or wrong answers</li>
            <li>Maps your RIASEC profile to IT career paths</li>
            <li>You can retake the assessment at any time</li>
          </ul>
          <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                setIdx(0);
                setStage("questions");
              }}
            >
              {Object.keys(answers).length > 0 ? "Resume Assessment" : "Start Assessment"}
            </button>
            {result && (
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => setStage("result")}
              >
                View Latest Result
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  if (stage === "result" && result) {
    const maxVal = Math.max(...Object.values(result.riasec_profile || { I: 1 }), 0.25);
    return (
      <div className="container">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem", marginBottom: "1rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>Your Assessment Result</h2>
            <p style={{ color: "var(--muted)", margin: 0 }}>
              Holland RIASEC interest profile and top-matching IT career paths
            </p>
          </div>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => {
              setAnswers({});
              setIdx(0);
              setStage("questions");
            }}
          >
            Retake Assessment
          </button>
        </div>

        <div className="grid grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Interest Profile (RIASEC)</h3>
            {Object.entries(RIASEC_NAMES).map(([code, label]) => {
              const val = result.riasec_profile?.[code] || 0;
              const widthPct = Math.round((val / maxVal) * 100);
              return (
                <div key={code} className="bar-row">
                  <span>{label}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${widthPct}%` }} />
                  </div>
                  <strong style={{ textAlign: "right" }}>{Math.round(val * 100)}%</strong>
                </div>
              );
            })}
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
            <div>
              <h3 style={{ marginTop: 0 }}>Top Matches</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
                {(result.top_matches || []).map((m) => (
                  <div
                    key={m.path_id}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "0.75rem",
                      background: "#f8fafc",
                      borderRadius: "8px",
                      border: "1px solid var(--border)",
                    }}
                  >
                    <div>
                      <strong>{m.name}</strong>
                      <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>{m.reason}</div>
                    </div>
                    <strong style={{ color: "var(--primary)" }}>{m.score}%</strong>
                  </div>
                ))}
              </div>
            </div>

            <button
              type="button"
              className="btn btn-primary"
              style={{ marginTop: "1rem" }}
              onClick={() =>
                navigate(
                  `/chat?ask=${encodeURIComponent(
                    `My top matched path is ${result.top_matches?.[0]?.name || "Software Development Engineer"}. Explain why this fits and what I should learn first.`
                  )}`
                )
              }
            >
              Discuss results with the agent
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: "680px" }}>
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
          <h3 style={{ margin: 0 }}>{assessment.title}</h3>
          <span className="badge">Question {idx + 1} of {total}</span>
        </div>

        <div className="bar-track" style={{ marginBottom: "0.85rem" }}>
          <div className="bar-fill" style={{ width: `${Math.round(((idx + 1) / total) * 100)}%` }} />
        </div>

        <div style={{ display: "flex", gap: "0.3rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          {questions.map((_, qIdx) => (
            <button
              key={qIdx}
              type="button"
              onClick={() => setIdx(qIdx)}
              style={{
                width: "28px",
                height: "28px",
                borderRadius: "6px",
                border: qIdx === idx ? "2px solid var(--accent)" : "1px solid var(--border)",
                background: answers[qIdx] ? "var(--primary)" : "#fff",
                color: answers[qIdx] ? "#fff" : "var(--muted)",
                fontWeight: 700,
                fontSize: "0.75rem",
                cursor: "pointer",
              }}
              title={`Go to question ${qIdx + 1}`}
            >
              {qIdx + 1}
            </button>
          ))}
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <p style={{ fontWeight: 600, fontSize: "1.05rem", marginBottom: "1rem" }}>
          {currentQ?.prompt}
        </p>

        <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem", marginBottom: "1.25rem" }}>
          {currentQ?.options.map((opt, oIdx) => {
            const selected = answers[idx] === opt.riasec_code;
            return (
              <button
                key={oIdx}
                type="button"
                onClick={() => selectOption(opt.riasec_code)}
                style={{
                  textAlign: "left",
                  padding: "0.85rem 1rem",
                  borderRadius: "8px",
                  border: selected ? "2px solid var(--primary)" : "1px solid var(--border)",
                  background: selected ? "var(--primary-light)" : "#fff",
                  cursor: "pointer",
                  fontSize: "0.94rem",
                  fontWeight: selected ? 600 : 400,
                }}
              >
                {opt.label}
              </button>
            );
          })}
        </div>

        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <button
            type="button"
            className="btn btn-outline"
            disabled={idx === 0}
            onClick={() => setIdx((i) => Math.max(0, i - 1))}
          >
            Back
          </button>

          {idx < total - 1 ? (
            <button
              type="button"
              className="btn btn-primary"
              disabled={!answers[idx]}
              onClick={() => setIdx((i) => i + 1)}
            >
              Next
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-primary"
              disabled={submitting}
              onClick={submit}
            >
              {submitting ? "Scoring..." : "Submit Assessment"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
