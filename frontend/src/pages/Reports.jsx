import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Search, Plus, Eye } from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
import { apiRequest } from "../api/client";
import "../styles/Style.css";

function formatReportDate(isoString) {
  if (!isoString) return "—";
  return String(isoString).slice(0, 10);
}

function Reports() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const { projects, categoryNames } = useProjects();

  const initialProjectFilter =
    location.state?.selectedProject || searchParams.get("project") || "All";
  const initialCategoryFilter =
    location.state?.selectedCategory || searchParams.get("category") || "All";

  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState(initialProjectFilter);
  const [categoryFilter, setCategoryFilter] = useState(initialCategoryFilter);
  const [filter, setFilter] = useState("All");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [page, setPage] = useState(1);

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const pageSize = 20;

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search.trim());
      setPage(1);
    }, 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    let active = true;
    async function loadReports() {
      setLoading(true);
      setError("");
      try {
        const tzOffset = -new Date().getTimezoneOffset();
        const res = await apiRequest("/api/bugs", {
          params: {
            search: debouncedSearch || undefined,
            project_name: projectFilter !== "All" ? projectFilter : undefined,
            category: categoryFilter !== "All" ? categoryFilter : undefined,
            status: filter !== "All" ? filter : undefined,
            from_date: fromDate || undefined,
            to_date: toDate || undefined,
            tz_offset_minutes: tzOffset,
            page,
            page_size: pageSize,
          },
        });
        if (active) {
          setItems(Array.isArray(res?.items) ? res.items : []);
          setTotal(Number(res?.total) || 0);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load bug reports.");
          setItems([]);
          setTotal(0);
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    loadReports();
    return () => {
      active = false;
    };
  }, [debouncedSearch, projectFilter, categoryFilter, filter, fromDate, toDate, page]);

  const handleProjectFilterChange = (value) => {
    setProjectFilter(value);
    setPage(1);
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
    setPage(1);
    const nextParams = new URLSearchParams(searchParams);
    if (value === "All") {
      nextParams.delete("category");
    } else {
      nextParams.set("category", value);
    }
    setSearchParams(nextParams, { replace: true });
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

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
            <option key={project.project_id || project.id} value={project.name}>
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
          {categoryNames.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>

        <select
          className="filter-select"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="All">All Status</option>
          <option value="New">New</option>
          <option value="Pending">Pending</option>
          <option value="Duplicate">Duplicate</option>
        </select>

        <input
          type="date"
          className="filter-select"
          aria-label="From date"
          title="From date"
          value={fromDate}
          onChange={(e) => {
            setFromDate(e.target.value);
            setPage(1);
          }}
        />

        <input
          type="date"
          className="filter-select"
          aria-label="To date"
          title="To date"
          value={toDate}
          onChange={(e) => {
            setToDate(e.target.value);
            setPage(1);
          }}
        />
      </div>

      {error && (
        <div className="error-message" style={{ marginBottom: 16 }}>
          {error}
        </div>
      )}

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
              {items.map((report) => (
                <tr key={report.bug_id}>
                  <td>{report.report_id}</td>
                  <td className="report-title-cell">{report.summary}</td>
                  <td>{report.project_name}</td>
                  <td>{report.category}</td>
                  <td>{formatReportDate(report.submitted_at)}</td>
                  <td>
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
                  </td>
                  <td>
                    <button
                      className="view-button"
                      onClick={() => navigate(`/results?bugId=${report.bug_id}`)}
                    >
                      <Eye size={14} /> View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {loading ? (
            <div className="empty-state">Loading bug reports...</div>
          ) : (
            items.length === 0 && (
              <div className="empty-state">
                {projectFilter !== "All"
                  ? `No bug reports found for project "${projectFilter}".`
                  : categoryFilter !== "All"
                  ? `No bug reports found for category "${categoryFilter}".`
                  : "No matching reports found."}
              </div>
            )
          )}
        </div>

        {totalPages > 1 && (
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              padding: "14px 20px",
              borderTop: "1px solid #edf0f5",
              fontSize: 12,
              color: "#64748b",
            }}
          >
            <span>
              Page {page} of {totalPages} ({total} total reports)
            </span>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="cancel-button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </button>
              <button
                type="button"
                className="cancel-button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Reports;
