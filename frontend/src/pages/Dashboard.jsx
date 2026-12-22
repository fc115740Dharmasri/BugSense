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
import { PROJECT_CATEGORIES } from "../context/ProjectsContext";
import "../styles/Style.css";

function Dashboard() {
  const navigate = useNavigate();

  const reports = [
    { title: "Login button not responding", project: "Web Application", status: "Duplicate" },
    { title: "Page loading takes too long", project: "Mobile Application", status: "Pending" },
    { title: "Invalid password error", project: "Admin Dashboard", status: "New" },
  ];

  return (
    <div className="dashboard-page">
      <div className="dashboard-heading">
        <h1>Dashboard</h1>
        <p>Welcome to BugSense. Monitor and manage your bug reports.</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon purple"><FolderKanban /></div>
          <div className="stat-info"><span>Total Projects</span><h2>3</h2></div>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue"><FileText /></div>
          <div className="stat-info"><span>Total Bug Reports</span><h2>24</h2></div>
        </div>

        <div className="stat-card">
          <div className="stat-icon green"><CopyCheck /></div>
          <div className="stat-info"><span>Duplicates Found</span><h2>8</h2></div>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange"><Layers /></div>
          <div className="stat-info"><span>Total Project Categories</span><h2>{PROJECT_CATEGORIES.length}</h2></div>
        </div>
      </div>

      <div className="dashboard-bottom">
        <section className="dashboard-card">
          <div className="section-heading">
            <h3>Recent Bug Reports</h3>
            <Link to="/reports">View All</Link>
          </div>

          {reports.map((report, index) => (
            <div className="recent-report" key={index}>
              <div className="report-icon"><Bug size={19} /></div>
              <div className="report-info">
                <h4>{report.title}</h4>
                <p>{report.project}</p>
              </div>
              <span className={`status ${
                report.status === "Duplicate"
                  ? "duplicate-status"
                  : report.status === "Pending"
                  ? "pending-status"
                  : "new-status"
              }`}>
                {report.status}
              </span>
            </div>
          ))}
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