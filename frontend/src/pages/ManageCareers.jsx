import { useEffect, useState } from "react";
import api from "../api";

export default function ManageCareers() {
  const [paths, setPaths] = useState([]);
  const [categories, setCategories] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    category_id: "",
    path_name: "",
    description: "",
    difficulty: "Intermediate",
    salary_range: "",
    typical_entry: "",
    certifications: "",
    R: 0.25,
    I: 0.35,
    A: 0.1,
    S: 0.05,
    E: 0.1,
    C: 0.15,
  });
  const [msg, setMsg] = useState("");

  async function load() {
    const [pRes, cRes] = await Promise.all([
      api.get("/admin/careers"),
      api.get("/careers/categories"),
    ]);
    setPaths(pRes.data);
    setCategories(cRes.data);
    if (!form.category_id && cRes.data.length > 0) {
      setForm((f) => ({ ...f, category_id: cRes.data[0].category_id }));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function addPath(e) {
    e.preventDefault();
    await api.post("/admin/careers", {
      category_id: form.category_id,
      path_name: form.path_name,
      description: form.description,
      difficulty: form.difficulty,
      salary_range: form.salary_range,
      typical_entry: form.typical_entry,
      certifications: form.certifications,
      riasec_tags: {
        R: Number(form.R),
        I: Number(form.I),
        A: Number(form.A),
        S: Number(form.S),
        E: Number(form.E),
        C: Number(form.C),
      },
    });
    setMsg(`Created career path '${form.path_name}'.`);
    setShowAdd(false);
    setForm((f) => ({ ...f, path_name: "", description: "" }));
    load();
  }

  async function toggleArchive(path) {
    const nextStatus = path.status === "archived" ? "active" : "archived";
    await api.patch(`/admin/careers/${path.path_id}`, { status: nextStatus });
    load();
  }

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
        <div>
          <h2 style={{ margin: 0 }}>Manage Career Paths</h2>
          <p style={{ margin: 0, color: "var(--muted)" }}>
            Add, edit, or archive career paths and linked skills
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setShowAdd((s) => !s)}>
          {showAdd ? "Cancel" : "+ Add Career Path"}
        </button>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      {showAdd && (
        <div className="card" style={{ marginBottom: "1.25rem" }}>
          <h3 style={{ marginTop: 0 }}>New Career Path</h3>
          <form onSubmit={addPath}>
            <div className="grid grid-3">
              <div className="form-group">
                <label>Path Name</label>
                <input required value={form.path_name} onChange={(e) => setForm({ ...form, path_name: e.target.value })} />
              </div>
              <div className="form-group">
                <label>Category</label>
                <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                  {categories.map((c) => (
                    <option key={c.category_id} value={c.category_id}>{c.category_name}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>Difficulty</label>
                <select value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
                  <option>Beginner</option>
                  <option>Intermediate</option>
                  <option>Advanced</option>
                </select>
              </div>
            </div>
            <div className="form-group">
              <label>Description</label>
              <textarea rows={2} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            </div>
            <div className="grid grid-3">
              <div className="form-group">
                <label>Salary Range</label>
                <input value={form.salary_range} onChange={(e) => setForm({ ...form, salary_range: e.target.value })} placeholder="INR 4.5 - 9.0 LPA" />
              </div>
              <div className="form-group">
                <label>Typical Entry</label>
                <input value={form.typical_entry} onChange={(e) => setForm({ ...form, typical_entry: e.target.value })} placeholder="BCA / B.Tech" />
              </div>
              <div className="form-group">
                <label>Certifications</label>
                <input value={form.certifications} onChange={(e) => setForm({ ...form, certifications: e.target.value })} />
              </div>
            </div>
            <button type="submit" className="btn btn-primary">Save Career Path</button>
          </form>
        </div>
      )}

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Career Path</th>
              <th>Category</th>
              <th>Skills</th>
              <th>Roadmap</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {paths.map((p) => (
              <tr key={p.path_id}>
                <td><strong>{p.path_name}</strong></td>
                <td>{p.category_name}</td>
                <td>{p.skill_count}</td>
                <td>{p.milestone_count}</td>
                <td>
                  <span className={`badge ${p.status === "archived" ? "badge-warn" : "badge-ok"}`}>
                    {p.status}
                  </span>
                </td>
                <td>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => toggleArchive(p)}>
                    {p.status === "archived" ? "Restore" : "Archive"}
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
