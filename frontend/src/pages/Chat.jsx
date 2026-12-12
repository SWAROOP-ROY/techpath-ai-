import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api from "../api";
import ChatWindow from "../components/ChatWindow";
import SourceList from "../components/SourceList";

export default function Chat() {
  const [params, setParams] = useSearchParams();
  const [sessions, setSessions] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [activeSources, setActiveSources] = useState([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadSessions() {
    try {
      const { data } = await api.get("/chat/sessions");
      setSessions(data);
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    const ask = params.get("ask");
    if (ask) {
      setText(ask);
      setParams({}, { replace: true });
    }
  }, [params]);

  async function openSession(sid) {
    setSessionId(sid);
    try {
      const { data } = await api.get(`/chat/sessions/${sid}`);
      setMessages(data.messages);
      const lastWithSources = [...data.messages].reverse().find((m) => m.sources?.length > 0);
      setActiveSources(lastWithSources ? lastWithSources.sources : []);
    } catch {
      // ignore
    }
  }

  function startNewChat() {
    setSessionId(null);
    setMessages([]);
    setActiveSources([]);
  }

  async function send(overrideQuestion) {
    const question = (typeof overrideQuestion === "string" ? overrideQuestion : text).trim();
    if (question.length < 2 || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: question }]);
    if (typeof overrideQuestion !== "string") {
      setText("");
    }
    setLoading(true);
    try {
      const { data } = await api.post("/chat", {
        session_id: sessionId,
        message: question,
      });
      setSessionId(data.session_id);
      const agentMsg = {
        message_id: data.message_id,
        role: "agent",
        text: data.answer,
        sources: data.sources || [],
        reasoning: data.reasoning || [],
        confidence: data.confidence,
        feedback: null,
      };
      setMessages((prev) => [...prev, agentMsg]);
      setActiveSources(data.sources || []);
      loadSessions();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "agent",
          text:
            err.response?.data?.detail ||
            (!err.response
              ? "Cannot reach the backend server. Please make sure FastAPI and MongoDB are running."
              : "Something went wrong reaching the career agent. Please try again."),
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function handleFeedback(messageId, feedback) {
    try {
      await api.post(`/chat/messages/${messageId}/feedback`, { feedback });
      setMessages((prev) =>
        prev.map((m) => (m.message_id === messageId ? { ...m, feedback } : m))
      );
    } catch {
      // ignore
    }
  }

  return (
    <div className="container" style={{ maxWidth: "1260px" }}>
      <div className="chat-layout">
        {/* Left: Chat History */}
        <aside className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "0.75rem" }}>
          <div>
            <h3 style={{ marginTop: 0 }}>Chat History</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
              {sessions.length === 0 && (
                <span style={{ fontSize: "0.84rem", color: "var(--muted)" }}>
                  No saved conversations yet.
                </span>
              )}
              {sessions.map((s) => (
                <button
                  key={s.session_id}
                  type="button"
                  onClick={() => openSession(s.session_id)}
                  style={{
                    textAlign: "left",
                    padding: "0.55rem 0.65rem",
                    borderRadius: "8px",
                    border: s.session_id === sessionId ? "1px solid var(--primary)" : "1px solid var(--border)",
                    background: s.session_id === sessionId ? "var(--primary-light)" : "#f8fafc",
                    cursor: "pointer",
                    fontSize: "0.84rem",
                  }}
                >
                  <div style={{ fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {s.title}
                  </div>
                  <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
                    {s.message_count} messages
                  </div>
                </button>
              ))}
            </div>
          </div>
          <button type="button" className="btn btn-primary btn-sm" onClick={startNewChat}>
            + New Chat
          </button>
        </aside>

        {/* Center: Active Conversation */}
        <ChatWindow
          messages={messages}
          text={text}
          setText={setText}
          loading={loading}
          onSend={send}
          onFeedback={handleFeedback}
          onSelectSources={setActiveSources}
        />

        {/* Right: Sources Used */}
        <aside className="card">
          <h3 style={{ marginTop: 0 }}>Sources Used</h3>
          <SourceList sources={activeSources} />
        </aside>
      </div>
    </div>
  );
}
