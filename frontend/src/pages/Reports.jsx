import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Plus, Eye } from "lucide-react";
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
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [filter, setFilter] = useState("All");

  const query = search.trim().toLowerCase();
  const filteredReports = demoReports.filter((report) => {
    const matchesSearch =
      !query ||
      report.title.toLowerCase().includes(query) ||
      report.id.toLowerCase().includes(query) ||
      report.project.toLowerCase().includes(query);

    const matchesCategory =
      categoryFilter === "All" || report.category === categoryFilter;

    const matchesFilter = filter === "All" || report.status === filter;

    return matchesSearch && matchesCategory && matchesFilter;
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
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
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
            <div className="empty-state">No matching reports found.</div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Reports;