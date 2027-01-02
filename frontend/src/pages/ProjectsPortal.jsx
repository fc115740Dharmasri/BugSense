import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FolderKanban,
  Plus,
  ArrowRight,
  Users,
  Pencil,
  Trash2,
  Save,
  X,
} from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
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
  const {
    projects,
    categoryNames,
    loading,
    nextProjectId,
    refreshProjects,
    addProject,
    updateProject,
    deleteProject,
  } = useProjects();

  useEffect(() => {
    const timer = setTimeout(() => {
      refreshProjects();
    }, 0);
    return () => clearTimeout(timer);
  }, [refreshProjects]);

  const [showCreateCard, setShowCreateCard] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectCategory, setNewProjectCategory] = useState("");
  const [newProjectDescription, setNewProjectDescription] = useState("");
  const [createError, setCreateError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [editingProject, setEditingProject] = useState(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editError, setEditError] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [portalError, setPortalError] = useState("");

  const handleOpenCreate = () => {
    setNewProjectName("");
    setNewProjectCategory(categoryNames[0] || "");
    setNewProjectDescription("");
    setCreateError("");
    setEditingProject(null);
    setShowCreateCard(true);
  };

  const handleCreateProject = async (e) => {
    e.preventDefault();
    setCreateError("");
    const chosenCategory = newProjectCategory || categoryNames[0] || "";
    setSubmitting(true);

    const result = await addProject({
      name: newProjectName,
      category: chosenCategory,
      description: newProjectDescription,
    });

    setSubmitting(false);
    if (result.error) {
      setCreateError(result.error);
      return;
    }

    setNewProjectName("");
    setNewProjectCategory(categoryNames[0] || "");
    setNewProjectDescription("");
    setShowCreateCard(false);
  };

  const handleStartEdit = (project) => {
    setShowCreateCard(false);
    setConfirmDeleteId(null);
    setPortalError("");
    setEditingProject(project);
    setEditName(project.name || "");
    setEditDescription(project.description || "");
    setEditError("");
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingProject) return;
    setEditError("");
    setSavingEdit(true);
    const result = await updateProject(editingProject.project_id, {
      name: editName,
      description: editDescription,
    });
    setSavingEdit(false);
    if (result.error) {
      setEditError(result.error);
      return;
    }
    setEditingProject(null);
  };

  const handleConfirmDelete = async (project) => {
    setPortalError("");
    setDeletingId(project.project_id);
    const result = await deleteProject(project.project_id);
    setDeletingId(null);
    setConfirmDeleteId(null);
    if (result.error) {
      setPortalError(result.error);
    }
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

  const effectiveCreateCategory = newProjectCategory || categoryNames[0] || "";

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

      {portalError && (
        <div className="error-message" style={{ marginBottom: 18 }}>
          {portalError}
        </div>
      )}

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
                value={effectiveCreateCategory}
                onChange={(e) => setNewProjectCategory(e.target.value)}
                required
              >
                {categoryNames.length === 0 && (
                  <option value="">Loading categories...</option>
                )}
                {categoryNames.map((category) => (
                  <option key={category} value={category}>
                    {category}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Description</label>
              <textarea
                rows={3}
                placeholder="Optional short project description..."
                value={newProjectDescription}
                onChange={(e) => setNewProjectDescription(e.target.value)}
              />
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
              <button
                type="submit"
                className="primary-button"
                disabled={submitting || !effectiveCreateCategory}
              >
                <Plus size={16} />
                {submitting ? "Creating..." : "Create Project"}
              </button>
            </div>
          </form>
        </div>
      )}

      {editingProject && (
        <div className="form-card" style={{ marginBottom: 25, maxWidth: "100%" }}>
          <div className="form-title">
            <div className="report-form-icon">
              <Pencil size={20} />
            </div>
            <div style={{ flex: 1 }}>
              <h2>Edit Project ({editingProject.id})</h2>
              <p>
                Update project name or description (Category:{" "}
                {editingProject.category}).
              </p>
            </div>
            <button
              type="button"
              className="cancel-button"
              aria-label="Close edit"
              onClick={() => setEditingProject(null)}
            >
              <X size={16} />
            </button>
          </div>

          <form onSubmit={handleSaveEdit}>
            <div className="form-group">
              <label>
                Project Name <span>*</span>
              </label>
              <input
                type="text"
                value={editName}
                onChange={(e) => {
                  setEditName(e.target.value);
                  setEditError("");
                }}
                required
              />
            </div>

            <div className="form-group">
              <label>Description</label>
              <textarea
                rows={3}
                placeholder="Optional short project description..."
                value={editDescription}
                onChange={(e) => setEditDescription(e.target.value)}
              />
            </div>

            {editError && <div className="error-message">{editError}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="cancel-button"
                onClick={() => setEditingProject(null)}
                disabled={savingEdit}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="primary-button"
                disabled={savingEdit}
              >
                <Save size={15} />
                {savingEdit ? "Saving..." : "Save Project"}
              </button>
            </div>
          </form>
        </div>
      )}

      {loading && projects.length === 0 ? (
        <div className="reports-table-card">
          <div className="empty-state">Loading projects...</div>
        </div>
      ) : projects.length === 0 ? (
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
            const isConfirmingDelete = confirmDeleteId === project.project_id;

            return (
              <div
                className="project-card"
                key={project.project_id || project.id}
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
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    width: "100%",
                  }}
                >
                  <div className={`project-icon ${color}`}>
                    <FolderKanban size={25} />
                  </div>

                  {project.is_owner && (
                    <div
                      style={{ display: "flex", gap: 6 }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button
                        type="button"
                        className="cancel-button"
                        style={{ padding: "5px 8px", fontSize: 11 }}
                        title="Edit project"
                        aria-label={`Edit ${project.name}`}
                        onClick={() => handleStartEdit(project)}
                      >
                        <Pencil size={13} />
                      </button>
                      {isConfirmingDelete ? (
                        <>
                          <button
                            type="button"
                            className="remove-member-button"
                            style={{ padding: "5px 8px", fontSize: 11, fontWeight: 600 }}
                            disabled={deletingId === project.project_id}
                            onClick={() => handleConfirmDelete(project)}
                          >
                            {deletingId === project.project_id ? "..." : "Confirm"}
                          </button>
                          <button
                            type="button"
                            className="cancel-button"
                            style={{ padding: "5px 8px", fontSize: 11 }}
                            onClick={() => setConfirmDeleteId(null)}
                          >
                            <X size={13} />
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          className="remove-member-button"
                          style={{ padding: "5px 8px" }}
                          title="Delete project"
                          aria-label={`Delete ${project.name}`}
                          onClick={() => setConfirmDeleteId(project.project_id)}
                        >
                          <Trash2 size={13} />
                        </button>
                      )}
                    </div>
                  )}
                </div>

                <h3>{project.name}</h3>

                <p>
                  {project.description ||
                    `View and filter submitted bug reports associated with ${project.name}.`}
                </p>

                <div
                  className="project-meta"
                  style={{ justifyContent: "space-between", width: "100%" }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <FolderKanban size={15} />
                    {project.id} · {project.category}
                  </span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/projects/${project.project_id}/members`);
                    }}
                    title="Manage project members"
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 4,
                      background: "transparent",
                      border: "none",
                      color: "#4f46e5",
                      fontSize: 12,
                      fontWeight: 600,
                      cursor: "pointer",
                      padding: 0,
                    }}
                  >
                    <Users size={14} />
                    Members ({project.member_count ?? 1})
                  </button>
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
