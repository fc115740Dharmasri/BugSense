import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  FileText,
  ArrowLeft,
  Send,
  LoaderCircle,
  Plus,
} from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
import { apiRequest } from "../api/client";
import "../styles/Style.css";

const CREATE_NEW_PROJECT_VALUE = "__create_new_project__";

function NewReport() {
  const location = useLocation();
  const navigate = useNavigate();
  const {
    projects,
    categoryNames,
    summaryOnlyCategories,
    nextProjectId,
    addProject,
  } = useProjects();

  const initialSelectedProjectName = location.state?.selectedProject || "";
  const matchedInitialProject = initialSelectedProjectName
    ? projects.find((p) => p.name === initialSelectedProjectName)
    : null;
  const selectedCategory =
    location.state?.projectName || matchedInitialProject?.category || "";

  const [projectCategory, setProjectCategory] = useState(selectedCategory);
  const [projectName, setProjectName] = useState(initialSelectedProjectName);
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");

  const [showInlineCreate, setShowInlineCreate] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectCategory, setNewProjectCategory] = useState(selectedCategory);
  const [createError, setCreateError] = useState("");
  const [creatingProject, setCreatingProject] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isSummaryOnly = summaryOnlyCategories.includes(projectCategory);
  const effectiveInlineCategory =
    newProjectCategory || projectCategory || categoryNames[0] || "";

  const handleProjectSelectChange = (e) => {
    const value = e.target.value;
    if (value === CREATE_NEW_PROJECT_VALUE) {
      setShowInlineCreate(true);
      setNewProjectName("");
      setNewProjectCategory(projectCategory || categoryNames[0] || "");
      setCreateError("");
      return;
    }

    setShowInlineCreate(false);
    setCreateError("");
    setProjectName(value);
    setError("");

    const matched = projects.find((p) => p.name === value);
    if (matched?.category) {
      setProjectCategory(matched.category);
    }
  };

  const handleInlineCreateProject = async () => {
    setCreateError("");
    setCreatingProject(true);
    const result = await addProject({
      name: newProjectName,
      category: effectiveInlineCategory,
    });
    setCreatingProject(false);

    if (result.error) {
      setCreateError(result.error);
      return;
    }

    setProjectName(result.project.name);
    setProjectCategory(result.project.category);
    setNewProjectName("");
    setShowInlineCreate(false);
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    const selectedProjectObj = projects.find((p) => p.name === projectName);
    if (!projectCategory || !selectedProjectObj) {
      setError("Please select a project and category (or create a new project).");
      return;
    }

    if (!summary.trim()) {
      setError("Please enter a bug summary.");
      return;
    }

    if (!isSummaryOnly && !description.trim()) {
      setError("Description is required for this project category.");
      return;
    }

    setLoading(true);
    try {
      const result = await apiRequest("/api/bugs", {
        method: "POST",
        body: {
          project_id: selectedProjectObj.project_id,
          summary: summary.trim(),
          description: description.trim(),
        },
      });
      navigate(`/results?bugId=${result.bug_id}`, {
        state: { detectionResult: result },
      });
    } catch (err) {
      setError(err.message || "Failed to submit bug report.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="new-report-page">

      <button
        className="back-button"
        onClick={() => navigate("/projects")}
      >
        <ArrowLeft size={16} />
        Back to Projects
      </button>

      <div className="page-heading">
        <div>
          <h1>New Bug Report</h1>
          <p>Submit a bug report for duplicate detection.</p>
        </div>
      </div>

      <div className="form-card">

        <div className="form-title">
          <div className="report-form-icon">
            <FileText size={22} />
          </div>

          <div>
            <h2>Bug Report Details</h2>
            <p>Enter the details of the bug report below.</p>
          </div>
        </div>

        <form onSubmit={handleSubmit}>

          {/* PROJECT CATEGORY */}

          <div className="form-group">
            <label>
              Project Category <span>*</span>
            </label>

            <select
              value={projectCategory}
              onChange={(e) => {
                const nextCat = e.target.value;
                setProjectCategory(nextCat);
                setError("");
                const matched = projects.find((p) => p.name === projectName);
                if (matched && matched.category !== nextCat) {
                  setProjectName("");
                }
              }}
              required
            >
              <option value="">Select Project Category</option>
              {categoryNames.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>

            <small>Select a supported project category.</small>
          </div>

          {/* PROJECT NAME */}

          <div className="form-group">
            <label>
              Project <span>*</span>
            </label>

            <select
              value={showInlineCreate ? CREATE_NEW_PROJECT_VALUE : projectName}
              onChange={handleProjectSelectChange}
              required={!showInlineCreate}
            >
              <option value="">Select Project</option>
              {projects.map((project) => (
                <option key={project.project_id || project.id} value={project.name}>
                  {project.name} ({project.id} · {project.category})
                </option>
              ))}
              <option value={CREATE_NEW_PROJECT_VALUE}>
                + Create New Project
              </option>
            </select>

            <small>Select an existing project or create a new one.</small>
          </div>

          {showInlineCreate && (
            <div className="form-card" style={{ marginBottom: 22, padding: 20 }}>
              <div className="form-group">
                <label>New Project ID</label>
                <input type="text" value={nextProjectId} readOnly disabled />
                <small>Automatically assigned Project ID.</small>
              </div>

              <div className="form-group">
                <label>
                  New Project Name <span>*</span>
                </label>
                <input
                  type="text"
                  placeholder="Enter new project name"
                  value={newProjectName}
                  onChange={(e) => {
                    setNewProjectName(e.target.value);
                    setCreateError("");
                  }}
                />
              </div>

              <div className="form-group">
                <label>
                  Project Category <span>*</span>
                </label>
                <select
                  value={effectiveInlineCategory}
                  onChange={(e) => setNewProjectCategory(e.target.value)}
                >
                  {categoryNames.map((category) => (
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
                  onClick={() => {
                    setShowInlineCreate(false);
                    setCreateError("");
                  }}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="primary-button"
                  disabled={creatingProject || !effectiveInlineCategory}
                  onClick={handleInlineCreateProject}
                >
                  <Plus size={15} />
                  {creatingProject ? "Creating..." : "Create & Select"}
                </button>
              </div>
            </div>
          )}

          {/* SUMMARY */}

          <div className="form-group">
            <label>
              Summary <span>*</span>
            </label>

            <input
              type="text"
              placeholder="Enter a short summary of the bug"
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              maxLength={500}
              required
            />

            <small>{summary.length}/500 characters</small>
          </div>

          {/* DESCRIPTION */}

          <div className="form-group">
            <label>
              Description {!isSummaryOnly && <span>*</span>}
              {isSummaryOnly && (
                <span style={{ color: "#64748b", fontWeight: 400, marginLeft: 6 }}>
                  (Optional for {projectCategory} summary-only category)
                </span>
              )}
            </label>

            <textarea
              placeholder="Describe the bug in detail..."
              rows={6}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required={!isSummaryOnly}
            />

            <small>
              {isSummaryOnly
                ? `${projectCategory} uses a summary-only corpus; you may leave description blank or add extra context.`
                : "Provide steps to reproduce the bug and expected behaviour."}
            </small>
          </div>

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          <div className="form-actions">

            <button
              type="button"
              className="cancel-button"
              onClick={() => navigate("/projects")}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="primary-button"
              disabled={loading || creatingProject}
            >
              {loading ? (
                <>
                  <LoaderCircle className="loading-icon" size={17} />
                  Analyzing...
                </>
              ) : (
                <>
                  <Send size={16} />
                  Submit Bug Report
                </>
              )}
            </button>

          </div>

        </form>
      </div>
    </div>
  );
}

export default NewReport;
