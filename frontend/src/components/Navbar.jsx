import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <header className="navbar">
      <NavLink to="/" className="brand">
        {user?.role === "admin" ? "TechPath.AI | Admin" : "TechPath.AI"}
      </NavLink>

      <nav className="nav-links">
        {!user && (
          <>
            <NavLink to="/" end>Home</NavLink>
            <NavLink to="/explore">Explore</NavLink>
            <NavLink to="/login">Login</NavLink>
            <NavLink to="/register">Register</NavLink>
          </>
        )}

        {user?.role === "student" && (
          <>
            <NavLink to="/dashboard">Dashboard</NavLink>
            <NavLink to="/explore">Explore</NavLink>
            <NavLink to="/assessment">Assessment</NavLink>
            <NavLink to="/chat">Chat</NavLink>
            <NavLink to="/roadmap">Roadmap</NavLink>
            <NavLink to="/profile">Profile</NavLink>
            <button type="button" className="nav-btn" onClick={handleLogout}>
              Logout
            </button>
          </>
        )}

        {user?.role === "admin" && (
          <>
            <NavLink to="/admin">Dashboard</NavLink>
            <NavLink to="/admin/careers">Careers</NavLink>
            <NavLink to="/admin/kb">Knowledge Base</NavLink>
            <NavLink to="/admin/users">Users</NavLink>
            <NavLink to="/admin/analytics">Analytics</NavLink>
            <button type="button" className="nav-btn" onClick={handleLogout}>
              Logout
            </button>
          </>
        )}
      </nav>
    </header>
  );
}
