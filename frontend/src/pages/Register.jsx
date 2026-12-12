import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Register() {
  const { register, loading } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    class_std: "12th - PCM",
    password: "",
    confirmPassword: "",
  });
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!/^[0-9]{10}$/.test(form.phone)) {
      setError("Mobile number must be exactly 10 digits.");
      return;
    }
    try {
      await register({
        name: form.name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        class_std: form.class_std.trim(),
        password: form.password,
      });
      navigate("/login?registered=1");
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Registration failed. Check your inputs.");
    }
  }

  return (
    <div className="container" style={{ maxWidth: "560px" }}>
      <div className="card">
        <h2 style={{ marginTop: 0 }}>Create Student Account</h2>
        <p style={{ color: "var(--muted)", marginTop: "-0.4rem" }}>
          Join TechPath.AI to get personalised IT career guidance
        </p>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="grid grid-2">
            <div className="form-group">
              <label>Full Name *</label>
              <input
                required
                minLength={2}
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="Aarav Sharma"
              />
            </div>
            <div className="form-group">
              <label>Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="aarav@example.com"
              />
            </div>
          </div>

          <div className="grid grid-2">
            <div className="form-group">
              <label>Mobile Number (10 digits) *</label>
              <input
                required
                pattern="[0-9]{10}"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="9876543210"
              />
            </div>
            <div className="form-group">
              <label>Class / Stream *</label>
              <input
                required
                value={form.class_std}
                onChange={(e) => setForm({ ...form, class_std: e.target.value })}
                placeholder="12th - PCM or BCA 1st Year"
              />
            </div>
          </div>

          <div className="grid grid-2">
            <div className="form-group">
              <label>Password (min 8 chars) *</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>Confirm Password *</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.confirmPassword}
                onChange={(e) => setForm({ ...form, confirmPassword: e.target.value })}
              />
            </div>
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Creating Account..." : "Register Account"}
          </button>
        </form>

        <p style={{ textAlign: "center", fontSize: "0.88rem", marginTop: "1rem", marginBottom: 0 }}>
          Already registered? <Link to="/login">Login here</Link>
        </p>
      </div>
    </div>
  );
}
