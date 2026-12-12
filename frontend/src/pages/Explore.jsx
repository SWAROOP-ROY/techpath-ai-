import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api";

export default function Explore() {
  const [paths, setPaths] = useState([]);
  const [categories, setCategories] = useState([]);
  const [q, setQ] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/careers/categories").then((res) => setCategories(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    api
      .get("/careers", { params: { q, category_id: categoryId, difficulty } })
      .then((res) => setPaths(res.data))
      .finally(() => setLoading(false));
  }, [q, categoryId, difficulty]);

  return (
    <div className="container">
      <h2 style={{ marginBottom: "0.25rem" }}>Explore IT Career Paths</h2>
      <p style={{ color: "var(--muted)", marginTop: 0 }}>
        Search and filter career tracks curated in the knowledge base
      </p>

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <div className="grid grid-3">
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Search</label>
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. cloud, data, cyber..."
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Category</label>
            <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">All categories</option>
              {categories.map((c) => (
                <option key={c.category_id} value={c.category_id}>
                  {c.category_name}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label>Difficulty</label>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="">Any</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>
        </div>
      </div>

      {loading ? (
        <p>Loading career paths...</p>
      ) : paths.length === 0 ? (
        <div className="card">No matching career paths found.</div>
      ) : (
        <div className="grid grid-3">
          {paths.map((p) => (
            <div key={p.path_id} className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: "0.85rem" }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.4rem" }}>
                  <span className="badge">{p.category_name || "IT"}</span>
                  <span className="badge badge-warn">{p.difficulty}</span>
                </div>
                <h3 style={{ margin: "0 0 0.4rem", fontSize: "1.05rem" }}>{p.path_name}</h3>
                <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.86rem" }}>
                  {p.description}
                </p>
              </div>
              <Link to={`/careers/${p.path_id}`} className="btn btn-primary btn-sm">
                View Path
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
