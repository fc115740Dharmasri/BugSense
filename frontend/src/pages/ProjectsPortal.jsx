import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FolderKanban,
  Plus,
  ArrowRight,
  X,
} from "lucide-react";
import { PROJECT_CATEGORIES, useProjects } from "../context/ProjectsContext";
import "../styles/Style.css";

const ICON_COLORS = ["purple", "blue", "green"];

function getCategoryColor(category, index) {
  const normalized = String(category || "").toLowerCase();
  if (normalized === "firefox") return "purple";
  if (normalized === "vs code") return "blue";
  if (normalized === "apache") return "green";
  return ICON_COLORS[index % ICON_COLORS.length];
}

function ProjectsPortal() {
  const navigate = useNavigate();
  const { projects, nextProjectId, addProject } = useProjects();

  const [showCreateCard, setShowCreateCard] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectCategory, setNewProjectCategory] = useState("Firefox");
  const [createError, setCreateError] = useState("");

  const handleOpenCreate = () => {
    setNewProjectName("");
    setNewProjectCategory("Firefox");
    setCreateError("");
    setShowCreateCard(true);
  };

  const handleCreateProject = (e) => {
    e.preventDefault();
    setCreateError("");

    const result = addProject({
      name: newProjectName,
      category: newProjectCategory,
    });

    if (result.error) {
      setCreateError(result.error);
      return;
    }

    setNewProjectName("");
    setNewProjectCategory("Firefox");
    setShowCreateCard(false);
  };

  const openProjectReports = (project) => {
    navigate(`/reports?project=${encodeURIComponent(project.name)}`, {
      state: { selectedProject: project.name },
    });
  };

  const selectProjectForReport = (project) => {
    navigate("/new-report", {
      state: {
        selectedProject: project.name,
        projectName: project.category,
      },
    });
  };

  return (
    <div className="projects-page">
      <div className="page-heading">
        <div>
          <h1>Projects</h1>
          <p>
            Create and manage your projects, then click a project to view its
            bug reports.
          </p>
        </div>

        <button
          type="button"
          className="primary-button"
          onClick={handleOpenCreate}
        >
          <Plus size={16} />
          Add New Project
        </button>
      </div>

      {showCreateCard && (
        <div className="form-card" style={{ marginBottom: 25, maxWidth: "100%" }}>
          <div className="form-title">
            <div className="report-form-icon">
              <FolderKanban size={22} />
            </div>
            <div style={{ flex: 1 }}>
              <h2>Create New Project</h2>
              <p>Enter a project name and choose its associated category.</p>
            </div>
            <button
              type="button"
              className="cancel-button"
              aria-label="Close"
              onClick={() => setShowCreateCard(false)}
            >
              <X size={16} />
            </button>
          </div>

          <form onSubmit={handleCreateProject}>
            <div className="form-group">
              <label>Project ID</label>
              <input type="text" value={nextProjectId} readOnly disabled />
              <small>Automatically assigned Project ID.</small>
            </div>

            <div className="form-group">
              <label>
                Project Name <span>*</span>
              </label>
              <input
                type="text"
                placeholder="Enter project name (e.g. Payment Gateway)"
                value={newProjectName}
                onChange={(e) => {
                  setNewProjectName(e.target.value);
                  setCreateError("");
                }}
                required
              />
            </div>

            <div className="form-group">
              <label>
                Project Category <span>*</span>
              </label>
              <select
                value={newProjectCategory}
                onChange={(e) => setNewProjectCategory(e.target.value)}
                required
              >
                {PROJECT_CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {category}
                  </option>
                ))}
              </select>
            </div>

            {createError && <div className="error-message">{createError}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="cancel-button"
                onClick={() => setShowCreateCard(false)}
              >
                Cancel
              </button>
              <button type="submit" className="primary-button">
                <Plus size={16} />
                Create Project
              </button>
            </div>
          </form>
        </div>
      )}

      {projects.length === 0 ? (
        <div className="reports-table-card">
          <div className="empty-state">
            No projects created yet. Click &quot;+ Add New Project&quot; to get
            started.
          </div>
        </div>
      ) : (
        <div className="projects-grid">
          {projects.map((project, index) => {
            const color = getCategoryColor(project.category, index);

            return (
              <div
                className="project-card"
                key={project.id}
                onClick={() => openProjectReports(project)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    openProjectReports(project);
                  }
                }}
                style={{ cursor: "pointer" }}
              >
                <div className={`project-icon ${color}`}>
                  <FolderKanban size={25} />
                </div>

                <h3>{project.name}</h3>

                <p>
                  View and filter submitted bug reports associated with{" "}
                  {project.name}.
                </p>

                <div className="project-meta">
                  <FolderKanban size={15} />
                  <span>
                    {project.id} · {project.category}
                  </span>
                </div>

                <div className="project-card-actions">
                  <button
                    type="button"
                    className="project-select-button"
                    onClick={(e) => {
                      e.stopPropagation();
                      openProjectReports(project);
                    }}
                  >
                    View Reports
                    <ArrowRight size={15} />
                  </button>

                  <button
                    type="button"
                    className="project-select-button"
                    onClick={(e) => {
                      e.stopPropagation();
                      selectProjectForReport(project);
                    }}
                  >
                    Select Project
                    <ArrowRight size={15} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default ProjectsPortal;
