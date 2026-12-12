import { useEffect, useId, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  theme: "base",
  themeVariables: {
    primaryColor: "#ccfbf1",
    primaryTextColor: "#0f172a",
    primaryBorderColor: "#0d9488",
    lineColor: "#0f766e",
    secondaryColor: "#ffedd5",
    tertiaryColor: "#f8fafc",
    fontFamily: "Segoe UI, system-ui, sans-serif",
  },
});

const CATEGORY_VISUALS = {
  Cloud: {
    bg: "linear-gradient(135deg, #0f172a, #0e7490)",
    label: "Cloud & DevOps Track",
    subtitle: "Linux • Networking • Docker • AWS / Azure",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <path
          d="M15 35h19a8 8 0 0 0 1.4-15.87A11 11 0 0 0 14.3 16 9.5 9.5 0 0 0 15 35Z"
          fill="#2dd4bf"
          fillOpacity="0.25"
          stroke="#5eead4"
          strokeWidth="2.4"
        />
        <path d="M18 27h12M24 21v12" stroke="#fed7aa" strokeWidth="2.2" strokeLinecap="round" />
      </svg>
    ),
  },
  "Data and AI": {
    bg: "linear-gradient(135deg, #0f172a, #0f766e)",
    label: "Data Science & AI/ML Track",
    subtitle: "Python • Statistics • ML • LLM / RAG",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <circle cx="14" cy="14" r="4" stroke="#5eead4" strokeWidth="2.3" />
        <circle cx="34" cy="14" r="4" stroke="#fb923c" strokeWidth="2.3" />
        <circle cx="24" cy="34" r="4.5" fill="#2dd4bf" fillOpacity="0.3" stroke="#5eead4" strokeWidth="2.3" />
        <path d="M17.5 16.5 22 30M30.5 16.5 26 30M18 14h12" stroke="#cbd5e1" strokeWidth="2" />
      </svg>
    ),
  },
  Security: {
    bg: "linear-gradient(135deg, #1e1b4b, #0f766e)",
    label: "Cybersecurity Track",
    subtitle: "Networking • Linux • OWASP • SOC",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <path
          d="M24 7 38 13v10c0 9-6 15.5-14 18-8-2.5-14-9-14-18V13L24 7Z"
          fill="#2dd4bf"
          fillOpacity="0.22"
          stroke="#5eead4"
          strokeWidth="2.3"
        />
        <path d="m18.5 24 4 4 7.5-8" stroke="#fb923c" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  Software: {
    bg: "linear-gradient(135deg, #0f172a, #115e59)",
    label: "Software Engineering Track",
    subtitle: "DSA • OOP • Databases • System Design",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <rect x="7" y="10" width="34" height="28" rx="6" fill="#2dd4bf" fillOpacity="0.18" stroke="#5eead4" strokeWidth="2.2" />
        <path d="m18 20-5 4 5 4M30 20l5 4-5 4M26 18l-4 12" stroke="#fdba74" strokeWidth="2.3" strokeLinecap="round" />
      </svg>
    ),
  },
  Certifications: {
    bg: "linear-gradient(135deg, #0f172a, #9a3412)",
    label: "Exams & Certifications",
    subtitle: "GATE CS • NIMCET • AWS • Security+",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <circle cx="24" cy="19" r="10" fill="#fb923c" fillOpacity="0.25" stroke="#fdba74" strokeWidth="2.3" />
        <path d="m19 28-3 12 8-4 8 4-3-12" stroke="#5eead4" strokeWidth="2.2" strokeLinejoin="round" />
      </svg>
    ),
  },
  "Soft Skills": {
    bg: "linear-gradient(135deg, #0f172a, #0369a1)",
    label: "Communication, English & Interviews",
    subtitle: "Spoken Fluency • Resume • STAR Method",
    svg: (
      <svg width="46" height="46" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <path
          d="M10 13h28a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H21l-8 6v-6h-3a3 3 0 0 1-3-3V16a3 3 0 0 1 3-3Z"
          fill="#38bdf8"
          fillOpacity="0.22"
          stroke="#7dd3fc"
          strokeWidth="2.2"
          strokeLinejoin="round"
        />
        <path d="M16 21h16M16 26h10" stroke="#fed7aa" strokeWidth="2.2" strokeLinecap="round" />
      </svg>
    ),
  },
};

function MermaidBlock({ chart }) {
  const uid = useId().replace(/:/g, "");
  const [svg, setSvg] = useState("");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    setFailed(false);
    mermaid
      .render(`mmd_${uid}`, chart.trim())
      .then((res) => {
        if (active) setSvg(res.svg);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
    };
  }, [chart, uid]);

  if (failed) {
    return (
      <pre className="mermaid-fallback">
        <code>{chart}</code>
      </pre>
    );
  }

  if (!svg) {
    return <div className="mermaid-box">Rendering flowchart...</div>;
  }

  return (
    <div className="mermaid-box">
      <div className="mermaid-label">Visual Learning Flowchart</div>
      <div dangerouslySetInnerHTML={{ __html: svg }} />
    </div>
  );
}

export default function RichMessage({ text, sources }) {
  const primaryCategory = sources?.[0]?.category;
  const visual = CATEGORY_VISUALS[primaryCategory];

  return (
    <div className="rich-message">
      {visual && (
        <div className="career-banner" style={{ background: visual.bg }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
            {visual.svg}
            <div>
              <div style={{ fontWeight: 700, fontSize: "0.92rem", color: "#fff" }}>
                {visual.label}
              </div>
              <div style={{ fontSize: "0.78rem", color: "#cbd5e1" }}>
                {visual.subtitle}
              </div>
            </div>
          </div>
          <span className="badge" style={{ background: "rgba(255,255,255,0.16)", color: "#fff" }}>
            {primaryCategory}
          </span>
        </div>
      )}

      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ className, children, ...props }) {
            const lang = (className || "").replace("language-", "");
            const raw = String(children).replace(/\n$/, "");
            if (lang === "mermaid") {
              return <MermaidBlock chart={raw} />;
            }
            return (
              <code className={className} {...props}>
                {children}
              </code>
            );
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
