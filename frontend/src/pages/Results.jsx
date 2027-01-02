import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  CopyCheck,
  FileText,
  CheckCircle,
  RefreshCw,
  Pencil,
  Save,
  X,
} from "lucide-react";
import { useProjects } from "../context/ProjectsContext";
import { apiRequest } from "../api/client";
import "../styles/Style.css";

function Results() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const bugId = searchParams.get("bugId");
  const { projects, summaryOnlyCategories } = useProjects();

  const initialStateResult = location.state?.detectionResult || null;

  const [duplicateFound, setDuplicateFound] = useState(
    Boolean(initialStateResult?.duplicate_found)
  );
  const [duplicatePairs, setDuplicatePairs] = useState(
    Array.isArray(initialStateResult?.duplicate_pairs)
      ? initialStateResult.duplicate_pairs
      : []
  );
  const [reportDetail, setReportDetail] = useState(initialStateResult);
  const [threshold, setThreshold] = useState(
    initialStateResult?.detection?.threshold ?? null
  );
  const [loading, setLoading] = useState(!initialStateResult);
  const [rechecking, setRechecking] = useState(false);
  const [error, setError] = useState("");

  const [isEditing, setIsEditing] = useState(false);
  const [editProjectId, setEditProjectId] = useState("");
  const [editSummary, setEditSummary] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editError, setEditError] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const loadResults = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (bugId) {
        const res = await apiRequest(`/api/bugs/${bugId}/results`);
        setDuplicateFound(Boolean(res?.duplicateFound));
        setDuplicatePairs(Array.isArray(res?.duplicatePairs) ? res.duplicatePairs : []);
        setReportDetail(res?.report || null);
        setThreshold(res?.threshold ?? null);
      } else {
        const res = await apiRequest("/api/results");
        setDuplicateFound(Boolean(res?.duplicateFound));
        setDuplicatePairs(Array.isArray(res?.duplicatePairs) ? res.duplicatePairs : []);
        setReportDetail(null);
        setThreshold(null);
      }
    } catch (err) {
      setError(err.message || "Unable to load duplicate detection results.");
      setDuplicateFound(false);
      setDuplicatePairs([]);
    } finally {
      setLoading(false);
    }
  }, [bugId]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadResults();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadResults]);

  const handleRecheck = async () => {
    if (!bugId) return;
    setRechecking(true);
    setError("");
    try {
      await apiRequest(`/api/bugs/${bugId}/recheck`, { method: "POST" });
      await loadResults();
    } catch (err) {
      setError(err.message || "Unable to re-check report.");
    } finally {
      setRechecking(false);
    }
  };

  const handleStartEdit = () => {
    if (!reportDetail) return;
    setEditProjectId(String(reportDetail.project_id || ""));
    setEditSummary(reportDetail.summary || "");
    setEditDescription(reportDetail.description || "");
    setEditError("");
    setIsEditing(true);
  };

  const selectedEditProject = projects.find(
    (p) => String(p.project_id) === String(editProjectId)
  );
  const editCategory =
    selectedEditProject?.category || reportDetail?.category || "";
  const isEditSummaryOnly = summaryOnlyCategories.includes(editCategory);

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!bugId || !reportDetail) return;
    setEditError("");

    if (!editSummary.trim()) {
      setEditError("Summary is required.");
      return;
    }
    if (!isEditSummaryOnly && !editDescription.trim()) {
      setEditError("Description is required for this project category.");
      return;
    }

    setSavingEdit(true);
    try {
      const payload = {
        summary: editSummary.trim(),
        description: editDescription.trim(),
      };
      if (editProjectId && Number(editProjectId) !== Number(reportDetail.project_id)) {
        payload.project_id = Number(editProjectId);
      }
      await apiRequest(`/api/bugs/${bugId}`, {
        method: "PUT",
        body: payload,
      });
      setIsEditing(false);
      await loadResults();
    } catch (err) {
      setEditError(err.message || "Unable to update bug report.");
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <div>
      <button className="back-button" onClick={() => navigate("/reports")}>
        <ArrowLeft size={17} /> Back to Reports
      </button>

      <div className="page-heading">
        <div>
          <h1>Duplicate Detection Results</h1>
          <p>
            {reportDetail
              ? `Similarity analysis for ${reportDetail.report_id} in ${reportDetail.project_name} (${reportDetail.category}).`
              : "Review similar bug reports identified by BugSense."}
          </p>
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          {bugId && reportDetail?.can_edit && !isEditing && (
            <button
              type="button"
              className="cancel-button"
              onClick={handleStartEdit}
            >
              <Pencil size={15} />
              Edit Report
            </button>
          )}

          {bugId && reportDetail?.status === "Pending" && (
            <button
              type="button"
              className="primary-button"
              onClick={handleRecheck}
              disabled={rechecking}
            >
              <RefreshCw size={16} />
              {rechecking ? "Rechecking..." : "Re-run Detection"}
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="error-message" style={{ marginBottom: 18 }}>
          {error}
        </div>
      )}

      {bugId && isEditing && reportDetail && (
        <div className="form-card" style={{ marginBottom: 20, maxWidth: "100%" }}>
          <div className="form-title">
            <div className="report-form-icon">
              <Pencil size={20} />
            </div>
            <div style={{ flex: 1 }}>
              <h2>Edit Bug Report ({reportDetail.report_id})</h2>
              <p>Saving changes automatically re-runs NLP duplicate detection.</p>
            </div>
            <button
              type="button"
              className="cancel-button"
              aria-label="Close edit"
              onClick={() => setIsEditing(false)}
            >
              <X size={16} />
            </button>
          </div>

          <form onSubmit={handleSaveEdit}>
            {projects.length > 0 && (
              <div className="form-group">
                <label>Project</label>
                <select
                  value={editProjectId}
                  onChange={(e) => setEditProjectId(e.target.value)}
                >
                  {projects.map((p) => (
                    <option key={p.project_id} value={String(p.project_id)}>
                      {p.name} ({p.id} · {p.category})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="form-group">
              <label>
                Summary <span>*</span>
              </label>
              <input
                type="text"
                value={editSummary}
                onChange={(e) => {
                  setEditSummary(e.target.value);
                  setEditError("");
                }}
                maxLength={500}
                required
              />
              <small>{editSummary.length}/500 characters</small>
            </div>

            <div className="form-group">
              <label>
                Description {!isEditSummaryOnly && <span>*</span>}
                {isEditSummaryOnly && (
                  <span style={{ color: "#64748b", fontWeight: 400, marginLeft: 6 }}>
                    (Optional for {editCategory} summary-only category)
                  </span>
                )}
              </label>
              <textarea
                rows={5}
                value={editDescription}
                onChange={(e) => {
                  setEditDescription(e.target.value);
                  setEditError("");
                }}
                required={!isEditSummaryOnly}
              />
            </div>

            {editError && <div className="error-message">{editError}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="cancel-button"
                onClick={() => setIsEditing(false)}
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
                {savingEdit ? "Updating & Rechecking..." : "Save & Recheck"}
              </button>
            </div>
          </form>
        </div>
      )}

      {reportDetail && (
        <div className="reports-table-card" style={{ padding: 20, marginBottom: 20 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <div>
              <strong style={{ fontSize: 15, color: "#1e293b" }}>
                {reportDetail.report_id} · {reportDetail.summary}
              </strong>
              <p style={{ margin: "6px 0 0", fontSize: 12, color: "#64748b" }}>
                {reportDetail.project_name} · {reportDetail.category}
                {threshold !== null ? ` · Threshold: ${Math.round(threshold * 100)}%` : ""}
              </p>
            </div>
            <span
              className={`status ${
                reportDetail.status === "Duplicate"
                  ? "duplicate-status"
                  : reportDetail.status === "Pending"
                  ? "pending-status"
                  : "new-status"
              }`}
            >
              {reportDetail.status}
            </span>
          </div>
          {reportDetail.description && (
            <p style={{ margin: "12px 0 0", fontSize: 13, color: "#334155", whiteSpace: "pre-wrap" }}>
              {reportDetail.description}
            </p>
          )}
        </div>
      )}

      {loading ? (
        <div className="reports-table-card">
          <div className="empty-state">Loading duplicate detection results...</div>
        </div>
      ) : (
        <>
          {duplicateFound ? (
            <div className="result-summary-card">
              <div className="result-summary-icon">
                <CopyCheck size={25} />
              </div>
              <div>
                <h2>Potential Duplicate Found</h2>
                <p>
                  Similar reports exceeded the project category similarity
                  threshold.
                </p>
              </div>
            </div>
          ) : (
            <div className="no-duplicate-card">
              <CheckCircle size={25} />
              <div>
                <h3>No Duplicate Found</h3>
                <p>
                  No existing bug reports in the same project exceeded the
                  duplicate similarity threshold.
                </p>
              </div>
            </div>
          )}

          {duplicatePairs.length > 0 && (
            <>
              <div className="section-heading" style={{ marginTop: 22 }}>
                <h3>Duplicate Pairs ({duplicatePairs.length})</h3>
              </div>

              {duplicatePairs.map((pair, index) => (
                <div className="duplicate-pair-card" key={pair.pairId}>
                  <div className="duplicate-pair-header">
                    <div className="duplicate-pair-title">
                      <h3>Duplicate Pair {index + 1}</h3>
                      <span className="match-badge">
                        {pair.isPossibleDuplicate ? "Similar" : "Below Threshold"}
                      </span>
                    </div>

                    <div className="similarity-area">
                      <div className="similarity-label">
                        <span>Similarity</span>
                        <span>{pair.similarity}%</span>
                      </div>

                      <div className="similarity-track">
                        <div
                          className="similarity-fill"
                          style={{ width: `${pair.similarity}%` }}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="duplicate-pair-reports">
                    <div className="duplicate-pair-item">
                      <div className="matching-report-icon">
                        <FileText size={20} />
                      </div>
                      <div className="matching-report-info">
                        <h3>{pair.bugA.title}</h3>
                        <p>
                          {pair.bugA.id} · {pair.bugA.project} · {pair.bugA.category}
                        </p>
                      </div>
                    </div>

                    <span className="duplicate-pair-connector" aria-hidden="true">
                      +
                    </span>

                    <div className="duplicate-pair-item">
                      <div className="matching-report-icon">
                        <FileText size={20} />
                      </div>
                      <div className="matching-report-info">
                        <h3>{pair.bugB.title}</h3>
                        <p>
                          {pair.bugB.id} · {pair.bugB.project} · {pair.bugB.category}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </>
          )}
        </>
      )}
    </div>
  );
}

export default Results;
