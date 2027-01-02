import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";

import { ProjectsProvider } from "./context/ProjectsContext";
import Layout from "./layouts/Layout";
import {
  clearSession,
  getAuthToken,
  refreshCurrentAccount,
} from "./api/client";

import Home from "./pages/Home";
import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import ProjectsPortal from "./pages/ProjectsPortal";
import NewReport from "./pages/NewReport";
import Reports from "./pages/Reports";
import Results from "./pages/Results";

import Login from "./pages/Login";
import Register from "./pages/Register";
import ResetPassword from "./pages/ResetPassword";
import AcceptInvitation from "./pages/AcceptInvitation";
import Profile from "./pages/Profile.jsx";
import ProjectMembers from "./pages/ProjectMembers";

function ProtectedLayout() {
  const location = useLocation();
  const token = getAuthToken();
  const [status, setStatus] = useState(token ? "checking" : "unauthorized");

  useEffect(() => {
    let active = true;
    if (!token) {
      return;
    }

    refreshCurrentAccount()
      .then(() => {
        if (active) setStatus("authorized");
      })
      .catch(() => {
        clearSession();
        if (active) setStatus("unauthorized");
      });

    return () => {
      active = false;
    };
  }, [token]);

  if (!token || status === "unauthorized") {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  if (status === "checking") {
    return (
      <div className="auth-page">
        <div className="auth-card" style={{ textAlign: "center" }}>
          <p className="auth-subtitle" style={{ marginBottom: 0 }}>
            Verifying your BugSense session...
          </p>
        </div>
      </div>
    );
  }

  return <Layout />;
}

function App() {
  return (
    <ProjectsProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Home Page */}
          <Route path="/" element={<Home />} />

          {/* Authentication & Email-Link Pages */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/invite" element={<AcceptInvitation />} />

          {/* Main Protected Application */}
          <Route element={<ProtectedLayout />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/project-categories" element={<Projects />} />
            <Route path="/projects" element={<ProjectsPortal />} />
            <Route path="/new-report" element={<NewReport />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/results" element={<Results />} />
            <Route path="/profile" element={<Profile />} />
            <Route
              path="/projects/:projectId/members"
              element={<ProjectMembers />}
            />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ProjectsProvider>
  );
}

export default App;
