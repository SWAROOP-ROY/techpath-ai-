import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const POPULAR_PATHS = [
  {
    title: "Software Development",
    tag: "Code & APIs",
    desc: "APIs, DSA, full-stack web & backend engineering",
    sampleQ: "What skills and exams matter for a Software Development Engineer in India?",
  },
  {
    title: "Data Science & AI/ML",
    tag: "Analytics & AI",
    desc: "Python, statistics, machine learning & RAG systems",
    sampleQ: "How should I start a Data Science and AI/ML career after 12th or BCA?",
  },
  {
    title: "Cybersecurity",
    tag: "Defence & SOC",
    desc: "SOC analysis, network defence & OWASP security",
    sampleQ: "What certifications and skills are needed to become a Cybersecurity Analyst?",
  },
  {
    title: "Cloud & DevOps",
    tag: "AWS & Docker",
    desc: "AWS/Azure, Linux, Docker & CI/CD automation",
    sampleQ: "Is a BCA enough for a cloud career?",
  },
];

const AGENT_PIPELINE = [
  {
    step: "1. Route Query",
    detail: "LangGraph classifies your message: small talk is answered immediately, while IT career questions trigger knowledge retrieval.",
  },
  {
    step: "2. Vector Search",
    detail: "Your question is embedded with all-MiniLM-L6-v2 and matched against curated career guides in ChromaDB.",
  },
  {
    step: "3. Grade & Rewrite",
    detail: "The agent grades retrieved passages for relevance and automatically rewrites weak follow-up queries up to 2 times.",
  },
  {
    step: "4. Cite & Personalise",
    detail: "Generates a concise answer tailored to your class/RIASEC profile with verified [1][2] source citations.",
  },
];

export default function Home() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [activePipeline, setActivePipeline] = useState(0);

  return (
    <div className="container">
      <section className="hero">
        <span className="badge" style={{ background: "rgba(255,255,255,0.16)", color: "#ccfbf1", marginBottom: "0.75rem" }}>
          Agentic RAG • Holland RIASEC • Personalised Roadmaps
        </span>
        <h1>Find Your Right IT Career Path with Agentic AI</h1>
        <p style={{ maxWidth: "660px", marginBottom: "1.35rem" }}>
          Take a short 15-question RIASEC assessment, chat with the grounded TechPath RAG agent,
          and unlock a personalised IT roadmap with skills, resources, and Indian entrance exams.
        </p>
        <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
          <Link to={user ? "/assessment" : "/register"} className="btn btn-accent">
            Start Assessment
          </Link>
          <Link
            to={user ? "/chat" : "/explore"}
            className="btn btn-outline"
            style={{ background: "rgba(255,255,255,0.95)" }}
          >
            {user ? "Chat with Agent" : "Explore Career Paths"}
          </Link>
        </div>
      </section>

      <h2 style={{ marginBottom: "0.75rem" }}>Popular IT Career Paths</h2>
      <div className="grid grid-4" style={{ marginBottom: "2rem" }}>
        {POPULAR_PATHS.map((p) => (
          <div
            key={p.title}
            className="card card-interactive"
            style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "0.85rem" }}
          >
            <div>
              <span className="badge badge-warn" style={{ marginBottom: "0.45rem" }}>{p.tag}</span>
              <h3 style={{ margin: "0 0 0.35rem", fontSize: "1.02rem" }}>{p.title}</h3>
              <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.86rem" }}>{p.desc}</p>
            </div>
            <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
              <Link to="/explore" className="btn btn-primary btn-sm">
                Explore
              </Link>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => navigate(user ? `/chat?ask=${encodeURIComponent(p.sampleQ)}` : "/login")}
              >
                Ask Agent
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem", marginBottom: "1rem" }}>
          <h2 style={{ margin: 0 }}>Interactive Tour: How the Agent Thinks</h2>
          <span style={{ fontSize: "0.82rem", color: "var(--muted)" }}>Click any step to inspect</span>
        </div>

        <div className="grid grid-4" style={{ marginBottom: "1rem" }}>
          {AGENT_PIPELINE.map((item, i) => (
            <button
              key={item.step}
              type="button"
              onClick={() => setActivePipeline(i)}
              className="card"
              style={{
                textAlign: "center",
                fontWeight: 700,
                cursor: "pointer",
                background: activePipeline === i ? "var(--primary-light)" : "#f8fafc",
                borderColor: activePipeline === i ? "var(--primary)" : "var(--border)",
                color: activePipeline === i ? "var(--primary-dark)" : "var(--text)",
              }}
            >
              {item.step}
            </button>
          ))}
        </div>

        <div className="alert alert-success" style={{ marginBottom: 0 }}>
          <strong>{AGENT_PIPELINE[activePipeline].step}:</strong>{" "}
          {AGENT_PIPELINE[activePipeline].detail}
        </div>
      </div>
    </div>
  );
}
