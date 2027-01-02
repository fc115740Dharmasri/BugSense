import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  UserPlus,
  Users,
  Trash2,
  Mail,
  X,
} from "lucide-react";
import { apiRequest } from "../api/client";
import "../styles/Style.css";

function parseNumericProjectId(rawId) {
  const cleaned = String(rawId || "").trim().replace(/^PRJ-0*/i, "");
  return /^\d+$/.test(cleaned) ? cleaned : "";
}

function ProjectMembers() {
  const navigate = useNavigate();
  const { projectId } = useParams();
  const numericId = parseNumericProjectId(projectId);

  const [project, setProject] = useState(null);
  const [members, setMembers] = useState([]);
  const [invitations, setInvitations] = useState([]);
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [devInviteToken, setDevInviteToken] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const loadMembersData = useCallback(async () => {
    if (!numericId) {
      setMessage("Invalid project ID.");
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const detail = await apiRequest(`/api/projects/${numericId}`);
      setProject(detail);
      setMembers(Array.isArray(detail?.members) ? detail.members : []);
      if (detail?.is_owner) {
        try {
          const invList = await apiRequest(
            `/api/projects/${numericId}/invitations`
          );
          setInvitations(Array.isArray(invList) ? invList : []);
        } catch {
          setInvitations([]);
        }
      } else {
        setInvitations([]);
      }
    } catch (err) {
      setMessage(err.message || "Unable to load project members.");
    } finally {
      setLoading(false);
    }
  }, [numericId]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadMembersData();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadMembersData]);

  const handleInvite = async (e) => {
    e.preventDefault();
    if (!email.trim() || !numericId) return;

    setBusy(true);
    setMessage("");
    setDevInviteToken("");
    try {
      const res = await apiRequest(`/api/projects/${numericId}/invitations`, {
        method: "POST",
        body: { email: email.trim() },
      });
      setMessage(res?.message || "Invitation sent.");
      if (res?.dev_invite_token) {
        setDevInviteToken(res.dev_invite_token);
      }
      setEmail("");
      await loadMembersData();
    } catch (err) {
      setMessage(err.message || "Unable to send invitation.");
    } finally {
      setBusy(false);
    }
  };

  const cancelInvitation = async (invitationId) => {
    if (!numericId) return;
    setBusy(true);
    setMessage("");
    try {
      await apiRequest(
        `/api/projects/${numericId}/invitations/${invitationId}`,
        { method: "DELETE" }
      );
      setMessage("Invitation cancelled.");
      await loadMembersData();
    } catch (err) {
      setMessage(err.message || "Unable to cancel invitation.");
    } finally {
      setBusy(false);
    }
  };

  const removeMember = async (userId) => {
    if (!numericId) return;
    setBusy(true);
    setMessage("");
    try {
      await apiRequest(`/api/projects/${numericId}/members/${userId}`, {
        method: "DELETE",
      });
      setMessage("Member removed.");
      await loadMembersData();
    } catch (err) {
      setMessage(err.message || "Unable to remove member.");
    } finally {
      setBusy(false);
    }
  };

  const isOwner = Boolean(project?.is_owner);
  const pendingInvites = invitations.filter((i) => i.status === "pending");

  return (
    <div className="members-page">
      <button className="back-button" onClick={() => navigate("/projects")}>
        <ArrowLeft size={16} />
        Back to Projects
      </button>

      <div className="page-heading">
        <div>
          <h1>Project Members</h1>
          <p>
            {project
              ? `Manage members of ${project.name} (${project.id} · ${project.category}).`
              : `Manage members of Project ${projectId || ""}.`}
          </p>
        </div>
      </div>

      {isOwner && (
        <div className="members-card">
          <h2><UserPlus size={20} /> Invite Members</h2>

          <form className="invite-form" onSubmit={handleInvite}>
            <input
              type="email"
              placeholder="Enter member email address"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setMessage("");
              }}
              required
            />

            <button type="submit" className="primary-button" disabled={busy}>
              <UserPlus size={16} />
              {busy ? "Sending..." : "Send Invitation"}
            </button>
          </form>

          {message && (
            <div className="auth-message">
              {message}
              {devInviteToken && (
                <>
                  <br />
                  <Link
                    to={`/invite?token=${encodeURIComponent(devInviteToken)}`}
                    style={{ fontWeight: 700 }}
                  >
                    Open Dev Invitation Link
                  </Link>
                </>
              )}
            </div>
          )}
        </div>
      )}

      {!isOwner && message && <div className="auth-message">{message}</div>}

      {isOwner && pendingInvites.length > 0 && (
        <div className="members-card">
          <h2><Mail size={20} /> Pending Invitations ({pendingInvites.length})</h2>
          {pendingInvites.map((inv) => (
            <div className="member-row" key={inv.invitation_id}>
              <div className="member-avatar">
                {inv.email.charAt(0).toUpperCase()}
              </div>
              <div className="member-info">
                <strong>{inv.email}</strong>
                <span>Pending · expires {String(inv.expires_at).slice(0, 10)}</span>
              </div>
              <span className="member-role">Pending</span>
              <button
                type="button"
                className="remove-member-button"
                disabled={busy}
                onClick={() => cancelInvitation(inv.invitation_id)}
                title="Cancel invitation"
              >
                <X size={16} />
              </button>
            </div>
          ))}
        </div>
      )}

      <div className="members-card">
        <h2><Users size={20} /> Members ({members.length})</h2>

        {loading ? (
          <div className="empty-state">Loading project members...</div>
        ) : members.length === 0 ? (
          <div className="empty-state">No members found for this project.</div>
        ) : (
          members.map((member) => (
            <div className="member-row" key={member.user_id}>
              <div className="member-avatar">
                {(member.full_name || "M").charAt(0).toUpperCase()}
              </div>

              <div className="member-info">
                <strong>{member.full_name}</strong>
                <span>{member.email}</span>
              </div>

              <span className="member-role">{member.project_role}</span>

              {isOwner && member.project_role !== "Owner" && (
                <button
                  type="button"
                  className="remove-member-button"
                  disabled={busy}
                  onClick={() => removeMember(member.user_id)}
                  title="Remove member"
                >
                  <Trash2 size={17} />
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default ProjectMembers;
