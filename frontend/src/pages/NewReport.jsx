import React, { useState } from "react";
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
  const navigate = useNavigate();
  const location = useLocation();

  const [project, setProject] = useState(
    location.state?.projectName || ""
  );
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (!project || !summary.trim() || !description.trim()) {
      setError("Please fill in all required fields.");
      return;
    }

    setLoading(true);

    // Frontend demonstration only.
    // Replace this section with your backend API request later.
    setTimeout(() => {
      setLoading(false);
      setSuccess(true);
    }, 1500);
  };

  return (
    <div>
      <button className="back-button" onClick={() => navigate("/projects")}>
        <ArrowLeft size={17} /> Back to Projects
      </button>

      <div className="page-heading">
        <div>
          <h1>Submit Bug Report</h1>
          <p>Provide details about the issue you discovered.</p>
        </div>
      </div>

      <div className="form-card">
        <div className="form-title">
          <div className="report-form-icon"><FileText size={22} /></div>
          <div>
            <h2>Bug Report Details</h2>
            <p>Fields marked with * are required.</p>
          </div>
        </div>

        {error && <div className="error-message">{error}</div>}

        {success && (
          <div className="success-message">
            <CheckCircle size={17} /> Demo submission completed.
            This report has not yet been saved to the backend.
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Project <span>*</span></label>
            <select value={project} onChange={(e) => setProject(e.target.value)}>
              <option value="">Select a project</option>
              <option value="Web Application">Web Application</option>
              <option value="Mobile Application">Mobile Application</option>
              <option value="Admin Dashboard">Admin Dashboard</option>
            </select>
          </div>

          <div className="form-group">
            <label>Summary <span>*</span></label>
            <input
              type="text"
              placeholder="Briefly describe the bug"
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              maxLength={150}
            />
            <small>{summary.length}/150 characters</small>
          </div>

          <div className="form-group">
            <label>Description <span>*</span></label>
            <textarea
              placeholder="Explain the bug, steps to reproduce it, expected result and actual result..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={7}
            />
          </div>

          <div className="form-actions">
            <button
              type="button"
              className="cancel-button"
              onClick={() => navigate("/projects")}
            >
              Cancel
            </button>

            <button type="submit" className="primary-button" disabled={loading}>
              {loading ? (
                <>
                  <LoaderCircle size={16} className="loading-icon" />
                  Submitting...
                </>
              ) : (
                <>
                  <Send size={16} /> Submit Report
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