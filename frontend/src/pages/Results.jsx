import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  CopyCheck,
  FileText,
  CheckCircle,
} from "lucide-react";
import "../styles/Style.css";

const duplicatePairs = [
  {
    pairId: 1,
    similarity: 96,
    bugA: {
      id: "BUG-001",
      title: "Login button not responding",
      project: "Web Application",
      category: "Firefox",
    },
    bugB: {
      id: "BUG-014",
      title: "Login button click event not working",
      project: "Web Application",
      category: "Firefox",
    },
  },
  {
    pairId: 2,
    similarity: 84,
    bugA: {
      id: "BUG-003",
      title: "Invalid password error",
      project: "Admin Dashboard",
      category: "Firefox",
    },
    bugB: {
      id: "BUG-009",
      title: "User cannot login to the system",
      project: "Admin Dashboard",
      category: "Firefox",
    },
  },
];

function Results() {
  const navigate = useNavigate();

  // Demo result. Replace with actual backend response later.
  const duplicateFound = true;

  return (
    <div>
      <button className="back-button" onClick={() => navigate("/reports")}>
        <ArrowLeft size={17} /> Back to Reports
      </button>

      <div className="page-heading">
        <div>
          <h1>Duplicate Detection Results</h1>
          <p>Review similar bug reports identified by BugSense.</p>
        </div>
      </div>

      {duplicateFound ? (
        <>
          <div className="result-summary-card">
            <div className="result-summary-icon">
              <CopyCheck size={25} />
            </div>
            <div>
              <h2>Potential Duplicate Found</h2>
              <p>Similar reports were found in the existing report collection.</p>
            </div>
          </div>

          <div className="section-heading">
            <h3>Duplicate Pairs ({duplicatePairs.length})</h3>
          </div>

          {duplicatePairs.map((pair, index) => (
            <div className="duplicate-pair-card" key={pair.pairId}>
              <div className="duplicate-pair-header">
                <div className="duplicate-pair-title">
                  <h3>Duplicate Pair {index + 1}</h3>
                  <span className="match-badge">Similar</span>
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
      ) : (
        <div className="no-duplicate-card">
          <CheckCircle size={25} />
          <div>
            <h3>No Duplicate Found</h3>
            <p>No similar bug reports were identified.</p>
          </div>
        </div>
      )}

      <p className="result-note">
        Note: These are demonstration results. Actual matching reports and
        similarity scores must be received from your BugSense backend.
      </p>
    </div>
  );
}

export default Results;
