
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  FileText,
  ArrowLeft,
  Send,
  LoaderCircle,
  CheckCircle,
  Plus,
} from "lucide-react";
import { PROJECT_CATEGORIES, useProjects } from "../context/ProjectsContext";

import "../styles/Style.css";

const CREATE_NEW_PROJECT_VALUE = "__create_new_project__";

function NewReport() {
  const location = useLocation();
  const navigate = useNavigate();
  const { projects, nextProjectId, addProject } = useProjects();

  const initialSelectedProjectName = location.state?.selectedProject || "";
  const matchedInitialProject = initialSelectedProjectName
    ? projects.find((p) => p.name === initialSelectedProjectName)
    : null;
  const selectedCategory =
    location.state?.projectName || matchedInitialProject?.category || "";

  const [projectCategory, setProjectCategory] = useState(
    selectedCategory
  );
  const [projectName, setProjectName] = useState(initialSelectedProjectName);
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");

  const [showInlineCreate, setShowInlineCreate] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectCategory, setNewProjectCategory] = useState(
    selectedCategory || "Firefox"
  );
  const [createError, setCreateError] = useState("");

  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");

  const handleProjectSelectChange = (e) => {
    const value = e.target.value;
    if (value === CREATE_NEW_PROJECT_VALUE) {
      setShowInlineCreate(true);
      setNewProjectName("");
      setNewProjectCategory(projectCategory || "Firefox");
      setCreateError("");
      return;
    }

    setShowInlineCreate(false);
    setCreateError("");
    setProjectName(value);

    const matched = projects.find((p) => p.name === value);
    if (matched?.category) {
      setProjectCategory(matched.category);
    }
  };

  const handleInlineCreateProject = () => {
    setCreateError("");
    const result = addProject({
      name: newProjectName,
      category: newProjectCategory || projectCategory || "Firefox",
    });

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

  const handleSubmit = (e) => {
    e.preventDefault();

    setError("");
    setSuccess(false);

    if (!projectCategory || !projectName.trim() ||
        !summary.trim() || !description.trim()) {
      setError("Please fill in all required fields.");
      return;
    }

    setLoading(true);

    // Frontend demo submission
    setTimeout(() => {
      setLoading(false);
      setSuccess(true);

      setProjectName("");
      setSummary("");
      setDescription("");
    }, 1500);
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
              onChange={(e) => setProjectCategory(e.target.value)}
              required
            >
              <option value="">Select Project Category</option>
              <option value="Firefox">Firefox</option>
              <option value="VS Code">VS Code</option>
              <option value="Apache">Apache</option>
              <option value="Eclipse">Eclipse</option>
              <option value="KDE">KDE</option>
              <option value="Chromium">Chromium</option>
              <option value="Firefox for Android">Firefox for Android</option>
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
                <option key={project.id} value={project.name}>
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
                  value={newProjectCategory}
                  onChange={(e) => setNewProjectCategory(e.target.value)}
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
                  onClick={handleInlineCreateProject}
                >
                  <Plus size={15} />
                  Create &amp; Select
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
              maxLength={150}
              required
            />

            <small>{summary.length}/150 characters</small>
          </div>

          {/* DESCRIPTION */}

          <div className="form-group">
            <label>
              Description <span>*</span>
            </label>

            <textarea
              placeholder="Describe the bug in detail..."
              rows={6}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required
            />

            <small>
              Provide steps to reproduce the bug and expected behaviour.
            </small>
          </div>

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          {success && (
            <div className="success-message">
              <CheckCircle size={18} />
              Demo submission completed. Backend integration is still pending.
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
              disabled={loading}
            >
              {loading ? (
                <>
                  <LoaderCircle className="loading-icon" size={17} />
                  Submitting...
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
