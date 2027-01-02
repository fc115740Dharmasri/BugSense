import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
  FolderKanban,
  FileText,
  CopyCheck,
  PlusCircle,
  ArrowRight,
  Bug,
  Layers,
} from "lucide-react";
import { apiRequest } from "../api/client";
import "../styles/Style.css";

function Dashboard() {
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadDashboard() {
      setLoading(true);
      setError("");
      try {
        const data = await apiRequest("/api/dashboard");
        if (active && data) {
          setSummary(data);
        }
      } catch (err) {
        if (active) setError(err.message || "Unable to load dashboard summary.");
      } finally {
        if (active) setLoading(false);
      }
    }
    loadDashboard();
    return () => {
      active = false;
    };
  }, []);

  const reports = Array.isArray(summary?.recent_activity)
    ? summary.recent_activity.slice(0, 5)
    : [];

  return (
    <div className="dashboard-page">
      <div className="dashboard-heading">
        <h1>Dashboard</h1>
        <p>Welcome to BugSense. Monitor and manage your bug reports.</p>
      </div>

      {error && <div className="error-message" style={{ marginBottom: 18 }}>{error}</div>}

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon purple"><FolderKanban /></div>
          <div className="stat-info">
            <span>Total Projects</span>
            <h2>{loading ? "…" : (summary?.total_projects ?? 0)}</h2>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue"><FileText /></div>
          <div className="stat-info">
            <span>Total Bug Reports</span>
            <h2>{loading ? "…" : (summary?.total_bug_reports ?? 0)}</h2>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon green"><CopyCheck /></div>
          <div className="stat-info">
            <span>Duplicates Found</span>
            <h2>{loading ? "…" : (summary?.duplicate_reports ?? 0)}</h2>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange"><Layers /></div>
          <div className="stat-info">
            <span>Total Project Categories</span>
            <h2>{loading ? "…" : (summary?.total_project_categories ?? 0)}</h2>
          </div>
        </div>
      </div>

      <div className="dashboard-bottom">
        <section className="dashboard-card">
          <div className="section-heading">
            <h3>Recent Bug Reports</h3>
            <Link to="/reports">View All</Link>
          </div>

          {loading ? (
            <div className="empty-state">Loading recent bug reports...</div>
          ) : reports.length === 0 ? (
            <div className="empty-state">
              No bug reports submitted yet. Submit your first bug report to run
              duplicate detection.
            </div>
          ) : (
            reports.map((report) => (
              <div
                className="recent-report"
                key={report.bug_id}
                onClick={() => navigate(`/results?bugId=${report.bug_id}`)}
                style={{ cursor: "pointer" }}
              >
                <div className="report-icon"><Bug size={19} /></div>
                <div className="report-info">
                  <h4>{report.summary}</h4>
                  <p>
                    {report.project_name} · {report.category}
                  </p>
                </div>
                <span
                  className={`status ${
                    report.status === "Duplicate"
                      ? "duplicate-status"
                      : report.status === "Pending"
                      ? "pending-status"
                      : "new-status"
                  }`}
                >
                  {report.status}
                </span>
              </div>
            ))
          )}
        </section>

        <section className="dashboard-card">
          <div className="section-heading">
            <h3>Quick Actions</h3>
          </div>

          <button className="quick-action" onClick={() => navigate("/new-report")}>
            <PlusCircle size={19} />
            <span>Submit New Bug Report</span>
            <ArrowRight size={17} />
          </button>

          <button className="quick-action" onClick={() => navigate("/projects")}>
            <FolderKanban size={19} />
            <span>View Projects</span>
            <ArrowRight size={17} />
          </button>

          <button className="quick-action" onClick={() => navigate("/results")}>
            <CopyCheck size={19} />
            <span>View Duplicate Results</span>
            <ArrowRight size={17} />
          </button>
        </section>
      </div>
    </div>
  );
}

export default Dashboard;
