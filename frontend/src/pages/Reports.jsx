import { useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Search, Plus, Eye } from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
import "../styles/Style.css";

const CATEGORIES = [
  "Firefox",
  "VS Code",
  "Apache",
  "Eclipse",
  "KDE",
  "Chromium",
  "Firefox for Android",
];

const demoReports = [
  {
    id: "BUG-001",
    title: "Login button not responding",
    project: "Web Application",
    category: "Firefox",
    status: "Duplicate",
    date: "2026-12-08",
  },
  {
    id: "BUG-002",
    title: "Page loading takes too long",
    project: "Mobile Application",
    category: "Firefox for Android",
    status: "Pending",
    date: "2026-12-07",
  },
  {
    id: "BUG-003",
    title: "Invalid password error",
    project: "Admin Dashboard",
    category: "VS Code",
    status: "New",
    date: "2026-12-06",
  },
  {
    id: "BUG-004",
    title: "Profile image not updating",
    project: "Web Application",
    category: "Chromium",
    status: "Duplicate",
    date: "2026-12-05",
  },
];

function Reports() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const { projects } = useProjects();

  const initialProjectFilter =
    location.state?.selectedProject || searchParams.get("project") || "All";
  const initialCategoryFilter =
    location.state?.selectedCategory || searchParams.get("category") || "All";

  const [search, setSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState(initialProjectFilter);
  const [categoryFilter, setCategoryFilter] = useState(initialCategoryFilter);
  const [filter, setFilter] = useState("All");

  const handleProjectFilterChange = (value) => {
    setProjectFilter(value);
    const nextParams = new URLSearchParams(searchParams);
    if (value === "All") {
      nextParams.delete("project");
    } else {
      nextParams.set("project", value);
    }
    setSearchParams(nextParams, { replace: true });
  };

  const handleCategoryFilterChange = (value) => {
    setCategoryFilter(value);
    const nextParams = new URLSearchParams(searchParams);
    if (value === "All") {
      nextParams.delete("category");
    } else {
      nextParams.set("category", value);
    }
    setSearchParams(nextParams, { replace: true });
  };

  const query = search.trim().toLowerCase();
  const filteredReports = demoReports.filter((report) => {
    const matchesSearch =
      !query ||
      report.title.toLowerCase().includes(query) ||
      report.id.toLowerCase().includes(query) ||
      report.project.toLowerCase().includes(query);

    const matchesProject =
      projectFilter === "All" ||
      report.project.trim().toLowerCase() ===
        projectFilter.trim().toLowerCase();

    const matchesCategory =
      categoryFilter === "All" || report.category === categoryFilter;

    const matchesFilter = filter === "All" || report.status === filter;

    return matchesSearch && matchesProject && matchesCategory && matchesFilter;
  });

  return (
    <div>
      <div className="page-heading">
        <div>
          <h1>Bug Reports</h1>
          <p>View and manage submitted bug reports.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => navigate("/new-report")}
        >
          <Plus size={17} /> New Report
        </button>
      </div>

      <div className="reports-toolbar">
        <div className="reports-search">
          <Search size={18} />
          <input
            type="text"
            placeholder="Search by project, ID, or summary..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select
          className="filter-select"
          value={projectFilter}
          onChange={(e) => handleProjectFilterChange(e.target.value)}
        >
          <option value="All">All Projects</option>
          {projects.map((project) => (
            <option key={project.id} value={project.name}>
              {project.name}
            </option>
          ))}
        </select>

        <select
          className="filter-select"
          value={categoryFilter}
          onChange={(e) => handleCategoryFilterChange(e.target.value)}
        >
          <option value="All">All Categories</option>
          {CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>

        <select
          className="filter-select"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="All">All Status</option>
          <option value="New">New</option>
          <option value="Pending">Pending</option>
          <option value="Duplicate">Duplicate</option>
        </select>
      </div>

      <div className="reports-table-card">
        <div className="table-wrapper">
          <table className="reports-table">
            <thead>
              <tr>
                <th>Report ID</th>
                <th>Summary</th>
                <th>Project</th>
                <th>Category</th>
                <th>Date</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {filteredReports.map((report) => (
                <tr key={report.id}>
                  <td>{report.id}</td>
                  <td className="report-title-cell">{report.title}</td>
                  <td>{report.project}</td>
                  <td>{report.category}</td>
                  <td>{report.date}</td>
                  <td>
                    <span className={`status ${
                      report.status === "Duplicate"
                        ? "duplicate-status"
                        : report.status === "Pending"
                        ? "pending-status"
                        : "new-status"
                    }`}>
                      {report.status}
                    </span>
                  </td>
                  <td>
                    <button
                      className="view-button"
                      onClick={() => navigate("/results")}
                    >
                      <Eye size={14} /> View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {filteredReports.length === 0 && (
            <div className="empty-state">
              {projectFilter !== "All"
                ? `No bug reports found for project "${projectFilter}".`
                : categoryFilter !== "All"
                ? `No bug reports found for category "${categoryFilter}".`
                : "No matching reports found."}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Reports;