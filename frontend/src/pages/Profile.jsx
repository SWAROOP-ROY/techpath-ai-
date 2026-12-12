import { useState } from "react";
import api from "../api";
import { useAuth } from "../context/AuthContext";

export default function Profile() {
  const { user, refreshUser } = useAuth();
  const [form, setForm] = useState({
    name: user?.name || "",
    phone: user?.phone || "",
    class_std: user?.class_std || "",
    known_skills: (user?.known_skills || []).join(", "),
  });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function saveProfile(e) {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.patch("/auth/me", {
        name: form.name,
        phone: form.phone,
        class_std: form.class_std,
        known_skills: form.known_skills
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      await refreshUser();
      setMsg("Profile updated successfully.");
    } catch (error) {
      setErr(error.response?.data?.detail || "Failed to update profile.");
    }
  }

  async function updatePassword(e) {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/auth/change-password", pw);
      setPw({ current_password: "", new_password: "" });
      setMsg("Password changed successfully.");
    } catch (error) {
      setErr(error.response?.data?.detail || "Failed to change password.");
    }
  }

  return (
    <div className="container" style={{ maxWidth: "780px" }}>
      <h2>Your Profile</h2>
      {msg && <div className="alert alert-success">{msg}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Personal &amp; Academic Details</h3>
          <form onSubmit={saveProfile}>
            <div className="form-group">
              <label>Full Name</label>
              <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Mobile Number</label>
              <input value={form.phone} pattern="[0-9]{10}" onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Class / Stream</label>
              <input value={form.class_std} onChange={(e) => setForm({ ...form, class_std: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Known Skills (comma-separated)</label>
              <input
                value={form.known_skills}
                onChange={(e) => setForm({ ...form, known_skills: e.target.value })}
                placeholder="Python, Git & GitHub, Linux Command Line"
              />
            </div>
            <button type="submit" className="btn btn-primary">Save Profile</button>
          </form>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Change Password</h3>
          <form onSubmit={updatePassword}>
            <div className="form-group">
              <label>Current Password</label>
              <input
                type="password"
                required
                value={pw.current_password}
                onChange={(e) => setPw({ ...pw, current_password: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>New Password (min 8 chars)</label>
              <input
                type="password"
                required
                minLength={8}
                value={pw.new_password}
                onChange={(e) => setPw({ ...pw, new_password: e.target.value })}
              />
            </div>
            <button type="submit" className="btn btn-outline">Update Password</button>
          </form>
        </div>
      </div>
    </div>
  );
}
