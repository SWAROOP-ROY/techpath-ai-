import { useState } from "react";
import { Link } from "react-router-dom";
import RichMessage from "./RichMessage";

const QUICK_PROMPTS = [
  "Is a BCA enough for a cloud career?",
  "What skills do I need for Data Science?",
  "Tell me about GATE CS and NIMCET",
  "How to become a Cybersecurity Analyst?",
];

const FOLLOW_UPS = [
  "Give me 2 beginner project hacks for this",
  "What fresher salary and certifications apply?",
  "Show a step-by-step roadmap flowchart",
];

export default function ChatWindow({
  messages,
  text,
  setText,
  loading,
  onSend,
  onFeedback,
  onSelectSources,
}) {
  const [openReasoning, setOpenReasoning] = useState({});
  const [copiedIdx, setCopiedIdx] = useState(null);

  function copyAnswer(answerText, idx) {
    navigator.clipboard?.writeText(answerText);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 1500);
  }

  const lastIsAgent =
    messages.length > 0 && messages[messages.length - 1].role === "agent";

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
        <h3 style={{ margin: 0 }}>TechPath Agent</h3>
        <span className="badge">Grounded Agentic RAG</span>
      </div>

      <div className="alert alert-info" style={{ marginBottom: "0.15rem", padding: "0.5rem 0.75rem", fontSize: "0.8rem" }}>
        Answers are career guidance grounded in the curated knowledge base, not a guarantee of admission or employment.
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div style={{ textAlign: "center", padding: "1.5rem 0.75rem" }}>
            <p style={{ color: "var(--muted)", marginTop: 0 }}>
              Click a sample question below or type your own:
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0.5rem" }}>
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  type="button"
                  className="chip"
                  onClick={() => onSend(q)}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => {
          const isReasoningOpen = !!openReasoning[i];
          return (
            <div
              key={m.message_id || i}
              className={`bubble ${m.role}`}
              onClick={() => m.sources?.length && onSelectSources?.(m.sources)}
            >
              {m.role === "agent" && m.reasoning?.length > 0 && (
                <div style={{ marginBottom: "0.55rem" }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    style={{ fontSize: "0.75rem", padding: "0.2rem 0.55rem" }}
                    onClick={(e) => {
                      e.stopPropagation();
                      setOpenReasoning((prev) => ({ ...prev, [i]: !prev[i] }));
                    }}
                  >
                    {isReasoningOpen
                      ? "▲ Hide Agent Reasoning"
                      : `▼ View Agent Reasoning (${m.reasoning.length} steps)`}
                  </button>

                  {isReasoningOpen && (
                    <div className="reasoning-box" style={{ marginTop: "0.4rem", marginBottom: 0 }}>
                      <ul style={{ margin: "0.1rem 0 0 1.1rem", padding: 0 }}>
                        {m.reasoning.map((step, idx) => (
                          <li key={idx}>{step}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {m.role === "agent" ? (
                <RichMessage text={m.text} sources={m.sources} />
              ) : (
                <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>
              )}

              {m.role === "agent" && (
                <div
                  style={{
                    marginTop: "0.75rem",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    flexWrap: "wrap",
                    gap: "0.4rem",
                  }}
                >
                  <div style={{ display: "flex", gap: "0.4rem", alignItems: "center", flexWrap: "wrap" }}>
                    {m.sources?.length > 0 ? (
                      <span className="badge badge-ok">
                        {m.sources.length} source{m.sources.length > 1 ? "s" : ""}
                        {m.confidence ? ` • ${m.confidence}` : ""}
                      </span>
                    ) : (
                      m.confidence === "general" && (
                        <span className="badge badge-warn">✨ General AI Mentor</span>
                      )
                    )}
                    <Link to="/roadmap" className="btn btn-outline btn-sm">
                      View Roadmap
                    </Link>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        copyAnswer(m.text, i);
                      }}
                    >
                      {copiedIdx === i ? "Copied!" : "Copy"}
                    </button>
                  </div>

                  {m.message_id && (
                    <div style={{ display: "flex", gap: "0.3rem" }}>
                      <button
                        type="button"
                        className={`btn btn-sm ${m.feedback === "up" ? "btn-primary" : "btn-outline"}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          onFeedback(m.message_id, "up");
                        }}
                        title="Helpful"
                      >
                        👍
                      </button>
                      <button
                        type="button"
                        className={`btn btn-sm ${m.feedback === "down" ? "btn-danger" : "btn-outline"}`}
                        onClick={(e) => {
                          e.stopPropagation();
                          onFeedback(m.message_id, "down");
                        }}
                        title="Not helpful"
                      >
                        👎
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}

        {lastIsAgent && !loading && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", paddingTop: "0.25rem" }}>
            {FOLLOW_UPS.map((f) => (
              <button
                key={f}
                type="button"
                className="chip"
                onClick={() => onSend(f)}
              >
                ✨ {f}
              </button>
            ))}
          </div>
        )}

        {loading && (
          <div className="bubble agent">
            <div className="typing-dots" style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
              <span />
              <span />
              <span />
              <em style={{ color: "var(--muted)", fontSize: "0.84rem" }}>
                Retrieving, building flowchart &amp; verifying sources...
              </em>
            </div>
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: "0.5rem" }}>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && onSend()}
          placeholder="Type your IT career question..."
          maxLength={500}
        />
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => onSend()}
          disabled={loading || text.trim().length < 2}
        >
          Send
        </button>
      </div>
    </div>
  );
}
