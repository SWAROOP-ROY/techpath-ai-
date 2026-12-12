import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { login, loading } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const loggedIn = await login(email, password);
      navigate(loggedIn.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      if (!err.response) {
        setError("Cannot reach the backend server. Please make sure FastAPI is running.");
      } else {
        setError(err.response?.data?.detail || "Incorrect email or password");
      }
    }
  }

  return (
    <div className="container" style={{ maxWidth: "430px" }}>
      <div className="card">
        <h2 style={{ marginTop: 0, textAlign: "center" }}>Welcome Back</h2>
        <p style={{ color: "var(--muted)", textAlign: "center", marginTop: "-0.4rem" }}>
          Login to continue your IT career journey
        </p>

        {params.get("registered") && (
          <div className="alert alert-success">Account created! Please log in.</div>
        )}
        {params.get("expired") && (
          <div className="alert alert-info">Your session expired. Please log in again.</div>
        )}
        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="aarav@example.com"
            />
          </div>
          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Signing in..." : "Login"}
          </button>
        </form>

        <p style={{ textAlign: "center", fontSize: "0.88rem", marginTop: "1rem", marginBottom: 0 }}>
          New here? <Link to="/register">Register</Link>
        </p>
      </div>
    </div>
  );
}
