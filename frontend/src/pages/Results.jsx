import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  CopyCheck,
  FileText,
  CheckCircle,
} from "lucide-react";
import "../styles/Style.css";

const matches = [
  {
    id: "BUG-014",
    title: "Login button click event not working",
    project: "Web Application",
    category: "Firefox",
    similarity: 96,
  },
  {
    id: "BUG-009",
    title: "User cannot login to the system",
    project: "Admin Dashboard",
    category: "Firefox",
    similarity: 84,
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
            <h3>Matching Bug Reports ({matches.length})</h3>
          </div>

          {matches.map((match) => (
            <div className="matching-report" key={match.id}>
              <div className="matching-report-icon">
                <FileText size={20} />
              </div>

              <div className="matching-report-info">
                <h3>{match.title}</h3>
                <p>{match.id} · {match.project} · {match.category}</p>
              </div>

              <div className="similarity-area">
                <div className="similarity-label">
                  <span>Similarity</span>
                  <span>{match.similarity}%</span>
                </div>

                <div className="similarity-track">
                  <div
                    className="similarity-fill"
                    style={{ width: `${match.similarity}%` }}
                  />
                </div>
              </div>

              <span className="match-badge">Similar</span>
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