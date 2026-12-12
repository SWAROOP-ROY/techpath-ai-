import { useEffect, useState } from "react";
import api from "../api";

export default function KnowledgeBase() {
  const [docs, setDocs] = useState([]);
  const [file, setFile] = useState(null);
  const [category, setCategory] = useState("Cloud");
  const [title, setTitle] = useState("");
  const [statusLog, setStatusLog] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function loadDocs() {
    const { data } = await api.get("/admin/kb");
    setDocs(data);
  }

  useEffect(() => {
    loadDocs();
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF, Markdown (.md), or text (.txt) file.");
      return;
    }
    setError("");
    setBusy(true);
    setStatusLog([
      "Uploading document...",
      "Extracting & cleaning text...",
      "Splitting into overlapping chunks...",
      "Generating embeddings & upserting to ChromaDB...",
    ]);

    const fd = new FormData();
    fd.append("file", file);
    fd.append("category", category);
    if (title.trim()) fd.append("title", title.trim());

    try {
      const { data } = await api.post("/admin/kb", fd);
      setStatusLog([
        `Extracted & cleaned text... done`,
        `Split into ${data.chunk_count} chunks... done`,
        `Generated embeddings & upserted to ChromaDB... indexed`,
      ]);
      setFile(null);
      setTitle("");
      loadDocs();
    } catch (err) {
      setError(err.response?.data?.detail || "Upload failed.");
      setStatusLog([]);
    } finally {
      setBusy(false);
    }
  }

  async function reindex(docId) {
    setBusy(true);
    try {
      await api.post(`/admin/kb/${docId}/reindex`);
      loadDocs();
    } finally {
      setBusy(false);
    }
  }

  async function remove(docId) {
    setBusy(true);
    try {
      await api.delete(`/admin/kb/${docId}`);
      loadDocs();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container">
      <h2 style={{ marginBottom: "0.2rem" }}>Knowledge Base Management</h2>
      <p style={{ color: "var(--muted)", marginTop: 0 }}>
        Upload PDF, Markdown, or text documents that the RAG agent retrieves from
      </p>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-2" style={{ marginBottom: "1.25rem" }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Upload &amp; Index Document</h3>
          <form onSubmit={handleUpload}>
            <div className="form-group">
              <label>Document File (.pdf, .md, .txt)</label>
              <input
                type="file"
                accept=".pdf,.md,.txt"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </div>
            <div className="grid grid-2">
              <div className="form-group">
                <label>Category</label>
                <input value={category} onChange={(e) => setCategory(e.target.value)} required />
              </div>
              <div className="form-group">
                <label>Title (optional)</label>
                <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Defaults to filename" />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? "Indexing..." : "Upload and Index"}
            </button>
          </form>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Ingestion Status</h3>
          {statusLog.length === 0 ? (
            <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
              Select a document and click <strong>Upload and Index</strong> to split it into
              800-character chunks and embed it into ChromaDB.
            </p>
          ) : (
            <ul style={{ paddingLeft: "1.1rem", color: "var(--success)", fontSize: "0.9rem", lineHeight: 1.8 }}>
              {statusLog.map((line, idx) => (
                <li key={idx}>{line}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Document</th>
              <th>Category</th>
              <th>Chunks</th>
              <th>Status</th>
              <th>Indexed On</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.doc_id}>
                <td>
                  <strong>{d.title}</strong>
                  <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>{d.source_url}</div>
                </td>
                <td>{d.category}</td>
                <td>{d.chunk_count}</td>
                <td><span className="badge badge-ok">{d.status}</span></td>
                <td>{d.indexed_at ? d.indexed_at.slice(0, 10) : "-"}</td>
                <td style={{ display: "flex", gap: "0.4rem" }}>
                  <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => reindex(d.doc_id)}>
                    Re-index
                  </button>
                  <button type="button" className="btn btn-danger btn-sm" disabled={busy} onClick={() => remove(d.doc_id)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
