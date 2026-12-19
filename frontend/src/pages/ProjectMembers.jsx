
import React, { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  UserPlus,
  Users,
  Trash2,
} from "lucide-react";
import "../styles/Style.css";

function ProjectMembers() {
  const navigate = useNavigate();
  const { projectId } = useParams();

  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  const [members, setMembers] = useState([
    {
      id: 1,
      name: "Project Owner",
      email: "owner@example.com",
      role: "Owner",
    },
    {
      id: 2,
      name: "Team Member",
      email: "member@example.com",
      role: "Member",
    },
  ]);

  const handleInvite = (e) => {
    e.preventDefault();

    if (!email.trim()) return;

    setMessage(
      "Invitation UI completed. Sending invitation requires backend and email integration."
    );
    setEmail("");
  };

  const removeMember = (id) => {
    setMembers(members.filter((member) => member.id !== id));
  };

  return (
    <div className="members-page">
      <button className="back-button" onClick={() => navigate("/projects")}>
        <ArrowLeft size={16} />
        Back to Projects
      </button>

      <div className="page-heading">
        <div>
          <h1>Project Members</h1>
          <p>Manage members of Project {projectId || "1"}.</p>
        </div>
      </div>

      <div className="members-card">
        <h2><UserPlus size={20} /> Invite Members</h2>

        <form className="invite-form" onSubmit={handleInvite}>
          <input
            type="email"
            placeholder="Enter member email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <button type="submit" className="primary-button">
            <UserPlus size={16} />
            Send Invitation
          </button>
        </form>

        {message && <div className="auth-message">{message}</div>}
      </div>

      <div className="members-card">
        <h2><Users size={20} /> Members ({members.length})</h2>

        {members.map((member) => (
          <div className="member-row" key={member.id}>
            <div className="member-avatar">
              {member.name.charAt(0)}
            </div>

            <div className="member-info">
              <strong>{member.name}</strong>
              <span>{member.email}</span>
            </div>

            <span className="member-role">{member.role}</span>

            {member.role !== "Owner" && (
              <button
                className="remove-member-button"
                onClick={() => removeMember(member.id)}
                title="Remove member"
              >
                <Trash2 size={17} />
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default ProjectMembers;
