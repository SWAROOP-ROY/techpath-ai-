import { createContext, useContext, useEffect, useState } from "react";
import api from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("techpath_user");
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState(false);

  async function refreshUser() {
    const token = localStorage.getItem("techpath_token");
    if (!token) return null;
    try {
      const { data } = await api.get("/auth/me");
      localStorage.setItem("techpath_user", JSON.stringify(data));
      setUser(data);
      return data;
    } catch {
      return null;
    }
  }

  useEffect(() => {
    if (localStorage.getItem("techpath_token") && !user) {
      refreshUser();
    }
  }, []);

  async function login(email, password) {
    setLoading(true);
    try {
      const { data } = await api.post("/auth/login", { email, password });
      localStorage.setItem("techpath_token", data.access_token);
      const profile = await refreshUser();
      const finalUser = profile || {
        user_id: data.user_id,
        name: data.name,
        role: data.role,
      };
      localStorage.setItem("techpath_user", JSON.stringify(finalUser));
      setUser(finalUser);
      return finalUser;
    } finally {
      setLoading(false);
    }
  }

  async function register(payload) {
    setLoading(true);
    try {
      const { data } = await api.post("/auth/register", payload);
      return data;
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("techpath_token");
    localStorage.removeItem("techpath_user");
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
