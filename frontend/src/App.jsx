import { useCallback, useEffect, useMemo, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import api, {
  clearStoredAuth,
  extractApiError,
  getStoredAuth,
  setStoredAuth,
} from "./api/client";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import AuthPage from "./pages/AuthPage";
import AdminDashboard from "./pages/AdminDashboard";
import DonorDashboard from "./pages/DonorDashboard";
import ReceiverDashboard from "./pages/ReceiverDashboard";
import VolunteerDashboard from "./pages/VolunteerDashboard";

export default function App() {
  const [auth, setAuth] = useState(getStoredAuth());
  const [user, setUser] = useState(null);
  const [loadingUser, setLoadingUser] = useState(false);
  const [globalError, setGlobalError] = useState("");

  const logout = useCallback(() => {
    clearStoredAuth();
    setAuth(null);
    setUser(null);
  }, []);

  const fetchMe = useCallback(async () => {
    if (!auth?.access_token) {
      setUser(null);
      return;
    }

    setLoadingUser(true);
    setGlobalError("");
    try {
      const { data } = await api.get("/auth/me");
      setUser(data);
    } catch (err) {
      setGlobalError(extractApiError(err));
      logout();
    } finally {
      setLoadingUser(false);
    }
  }, [auth?.access_token, logout]);

  useEffect(() => {
    fetchMe();
  }, [fetchMe]);

  const handleLogin = async (payload) => {
    setGlobalError("");
    try {
      const { data } = await api.post("/auth/login", payload);
      setStoredAuth(data);
      setAuth(data);
      return { ok: true };
    } catch (err) {
      return { ok: false, message: extractApiError(err) };
    }
  };

  const handleRegister = async (payload) => {
    try {
      await api.post("/auth/register", payload);
      return { ok: true, message: "Registration successful. You can login now." };
    } catch (err) {
      return { ok: false, message: extractApiError(err) };
    }
  };

  const dashboard = useMemo(() => {
    if (!user?.role?.role_name) {
      return <p className="muted">Loading dashboard...</p>;
    }

    if (user.role.role_name === "admin") {
      return <AdminDashboard />;
    }
    if (user.role.role_name === "donor") {
      return <DonorDashboard user={user} />;
    }
    if (user.role.role_name === "receiver") {
      return <ReceiverDashboard user={user} />;
    }
    if (user.role.role_name === "volunteer") {
      return <VolunteerDashboard user={user} />;
    }
    return <p className="error-text">Unknown role: {user.role.role_name}</p>;
  }, [user]);

  return (
    <Routes>
      <Route
        path="/"
        element={
          auth?.access_token ? (
            <Navigate to="/dashboard" replace />
          ) : (
            <AuthPage onLogin={handleLogin} onRegister={handleRegister} />
          )
        }
      />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute isAuthenticated={Boolean(auth?.access_token)}>
            <Layout user={user || { full_name: "Loading...", role: { role_name: "..." }, status: "..." }} onLogout={logout}>
              {loadingUser ? <p className="muted">Loading profile...</p> : dashboard}
              {globalError && <p className="error-text">{globalError}</p>}
            </Layout>
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to={auth?.access_token ? "/dashboard" : "/"} replace />} />
    </Routes>
  );
}
