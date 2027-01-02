import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Bug, Users, CheckCircle } from "lucide-react";
import { apiRequest, isAuthenticated } from "../api/client";
import { useProjects } from "../context/ProjectsContext";
import "../styles/Style.css";
import "../styles/NewPages.css";

function AcceptInvitation() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { refreshProjects } = useProjects();
  const token = searchParams.get("token") || "";

  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [accepting, setAccepting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const loggedIn = isAuthenticated();

  useEffect(() => {
    let active = true;
    async function loadPreview() {
      if (!token) {
        setError("Invitation token is missing from the link.");
        setLoading(false);
        return;
      }
      setLoading(true);
      setError("");
      try {
        const data = await apiRequest("/api/invitations/preview", {
          auth: false,
          params: { token },
        });
        if (active) setPreview(data);
      } catch (err) {
        if (active) setError(err.message || "Invalid or expired invitation link.");
      } finally {
        if (active) setLoading(false);
      }
    }
    loadPreview();
    return () => {
      active = false;
    };
  }, [token]);

  const handleAccept = async () => {
    setError("");
    setAccepting(true);
    try {
      const res = await apiRequest("/api/invitations/accept", {
        method: "POST",
        body: { token },
      });
      await refreshProjects();
      setSuccessMessage(res?.message || "You joined the project.");
      setTimeout(() => {
        navigate("/projects", { replace: true });
      }, 600);
    } catch (err) {
      setError(err.message || "Could not accept invitation.");
    } finally {
      setAccepting(false);
    }
  };

  const nextUrl = encodeURIComponent(`/invite?token=${token}`);

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <Bug size={28} />
        </div>

        <h1>Project Invitation</h1>
        <p className="auth-subtitle">
          Join a BugSense project to collaborate on bug reports.
        </p>

        {loading ? (
          <div className="auth-message">Checking invitation details...</div>
        ) : error && !preview ? (
          <div className="auth-message">{error}</div>
        ) : successMessage ? (
          <div className="auth-message" style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <CheckCircle size={18} />
            <span>{successMessage}</span>
          </div>
        ) : preview ? (
          <div>
            <div className="auth-message">
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                <Users size={16} />
                <strong>{preview.project_name}</strong> ({preview.category})
              </div>
              <div>
                Invited by <strong>{preview.invited_by}</strong> for{" "}
                <strong>{preview.email}</strong>.
              </div>
            </div>

            {error && <div className="auth-message">{error}</div>}

            {loggedIn ? (
              <button
                type="button"
                className="auth-button"
                disabled={accepting}
                onClick={handleAccept}
              >
                {accepting ? "Joining Project..." : "Accept Invitation"}
              </button>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <Link
                  to={`/login?next=${nextUrl}`}
                  className="auth-button"
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    textDecoration: "none",
                  }}
                >
                  Login to Accept Invitation
                </Link>
                {!preview.account_exists && (
                  <Link
                    to={`/register?next=${nextUrl}`}
                    className="cancel-button"
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      textDecoration: "none",
                      height: 44,
                    }}
                  >
                    Create Account ({preview.email})
                  </Link>
                )}
              </div>
            )}
          </div>
        ) : null}

        <p className="auth-switch">
          Return to <Link to="/">Home</Link>
        </p>
      </div>
    </div>
  );
}

export default AcceptInvitation;
