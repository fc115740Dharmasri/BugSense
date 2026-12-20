
import React from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import Layout from "./layouts/Layout";

import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import NewReport from "./pages/NewReport";
import Reports from "./pages/Reports";
import Results from "./pages/Results";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Profile from "./pages/Profile.jsx";
import ProjectMembers from "./pages/ProjectMembers";

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* Authentication Pages */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Main Application */}
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="projects" element={<Projects />} />
          <Route path="new-report" element={<NewReport />} />
          <Route path="reports" element={<Reports />} />
          <Route path="results" element={<Results />} />

          {/* New Pages */}
          <Route path="profile" element={<Profile />} />
          <Route
            path="projects/:projectId/members"
            element={<ProjectMembers />}
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>

      </Routes>
    </BrowserRouter>
  );
}

export default App;
