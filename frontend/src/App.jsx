import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { ProjectsProvider } from "./context/ProjectsContext";
import Layout from "./layouts/Layout";

import Home from "./pages/Home";
import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import ProjectsPortal from "./pages/ProjectsPortal";
import NewReport from "./pages/NewReport";
import Reports from "./pages/Reports";
import Results from "./pages/Results";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Profile from "./pages/Profile.jsx";
import ProjectMembers from "./pages/ProjectMembers";

function App() {
  return (
    <ProjectsProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Home Page */}
          <Route path="/" element={<Home />} />

          {/* Authentication Pages */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Main Application */}
          <Route element={<Layout />}>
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
