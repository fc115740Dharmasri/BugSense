
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  FileText,
  ArrowLeft,
  Send,
  LoaderCircle,
  CheckCircle,
} from "lucide-react";

import "../styles/Style.css";

function NewReport() {
  const location = useLocation();
  const navigate = useNavigate();

  const selectedCategory = location.state?.projectName || "";

  const [projectCategory, setProjectCategory] = useState(
    selectedCategory
  );
  const [projectName, setProjectName] = useState("");
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");

  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");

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

            <input
              type="text"
              placeholder="Enter project name (e.g. Project 1)"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              required
            />

            <small>Enter your project name.</small>
          </div>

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
