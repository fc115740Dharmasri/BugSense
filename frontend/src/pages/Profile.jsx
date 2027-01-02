
import { useState, useEffect } from "react";
import {
  UserCircle,
  Camera,
  Pencil,
  Save,
  X,
  Mail,
  Briefcase,
  Users,
  UserPlus,
  Trash2,
} from "lucide-react";
import "../styles/NewPages.css";

const defaultProfile = {
  name: "User",
  email: "",
  role: "Developer",
  about: "",
  picture: "",
};

function isLeaderMember(member) {
  if (!member) return false;
  if (member.isLeader === true) return true;
  if (member.id === 1) return true;
  return String(member.role || "").toLowerCase().includes("leader");
}

function readCollaborationAccount() {
  try {
    const raw = localStorage.getItem("bugsenseAccount");
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed?.accountType === "collaboration" ? parsed : null;
  } catch {
    return null;
  }
}

function Profile() {
  const [profile, setProfile] = useState(defaultProfile);
  const [editProfile, setEditProfile] = useState(defaultProfile);
  const [isEditing, setIsEditing] = useState(false);
  const [message, setMessage] = useState("");

  const [collabAccount, setCollabAccount] = useState(readCollaborationAccount);
  const [isEditingTeam, setIsEditingTeam] = useState(false);
  const [editTeam, setEditTeam] = useState({
    teamName: "",
    teamTitle: "",
    teamDescription: "",
    teamPicture: "",
  });
  const [teamMessage, setTeamMessage] = useState("");

  const [newMemberName, setNewMemberName] = useState("");
  const [newMemberEmail, setNewMemberEmail] = useState("");
  const [newMemberRole, setNewMemberRole] = useState("");
  const [editingMemberId, setEditingMemberId] = useState(null);
  const [editMemberForm, setEditMemberForm] = useState({
    name: "",
    email: "",
    role: "",
  });
  const [memberMessage, setMemberMessage] = useState("");

  const isTeamLeader = collabAccount?.isTeamLeader !== false;

  const persistCollabAccount = (updatedAccount) => {
    setCollabAccount(updatedAccount);
    localStorage.setItem("bugsenseAccount", JSON.stringify(updatedAccount));
    window.dispatchEvent(new Event("bugsenseAccountUpdated"));
  };

  // Load saved profile
  useEffect(() => {
    const savedProfile = localStorage.getItem("bugsenseProfile");

    if (savedProfile) {
      const data = JSON.parse(savedProfile);
      setProfile(data);
      setEditProfile(data);
    }
  }, []);

  const handleEditTeam = () => {
    if (!collabAccount || !isTeamLeader) return;
    setEditTeam({
      teamName: collabAccount.teamName || "",
      teamTitle: collabAccount.teamTitle || "",
      teamDescription: collabAccount.teamDescription || "",
      teamPicture: collabAccount.teamPicture || "",
    });
    setIsEditingTeam(true);
    setTeamMessage("");
  };

  const handleTeamChange = (e) => {
    setEditTeam((prev) => ({
      ...prev,
      [e.target.name]: e.target.value,
    }));
  };

  const handleTeamImageUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setTeamMessage("Please select a valid image.");
      return;
    }

    const reader = new FileReader();
    reader.onloadend = () => {
      setEditTeam((prev) => ({
        ...prev,
        teamPicture: reader.result,
      }));
    };
    reader.readAsDataURL(file);
  };

  const handleSaveTeam = (e) => {
    e.preventDefault();
    if (!collabAccount || !isTeamLeader) return;

    const updatedAccount = {
      ...collabAccount,
      teamName: editTeam.teamName.trim(),
      teamTitle: editTeam.teamTitle.trim(),
      teamDescription: editTeam.teamDescription.trim(),
      teamPicture: editTeam.teamPicture,
    };

    persistCollabAccount(updatedAccount);
    setIsEditingTeam(false);
    setTeamMessage("Team details updated successfully!");
  };

  const handleCancelTeam = () => {
    setIsEditingTeam(false);
    setTeamMessage("");
  };

  const handleAddMember = (e) => {
    e.preventDefault();
    if (!collabAccount || !isTeamLeader) return;
    const trimmedName = newMemberName.trim();
    const trimmedEmail = newMemberEmail.trim();
    if (!trimmedName) return;

    const currentMembers = Array.isArray(collabAccount.members)
      ? collabAccount.members
      : [];
    const nextId =
      currentMembers.reduce(
        (max, member) => Math.max(max, Number(member.id) || 0),
        0
      ) + 1;

    const updatedAccount = {
      ...collabAccount,
      members: [
        ...currentMembers,
        {
          id: nextId,
          name: trimmedName,
          email: trimmedEmail,
          role: newMemberRole.trim() || "Member",
          emailVerified: false,
        },
      ],
    };

    persistCollabAccount(updatedAccount);

    setNewMemberName("");
    setNewMemberEmail("");
    setNewMemberRole("");
    setMemberMessage(`${trimmedName} added to the team!`);
  };

  const handleRemoveMember = (memberToRemove) => {
    if (!collabAccount || !isTeamLeader || isLeaderMember(memberToRemove)) {
      return;
    }

    const currentMembers = Array.isArray(collabAccount.members)
      ? collabAccount.members
      : [];
    const updatedAccount = {
      ...collabAccount,
      members: currentMembers.filter((m) => m.id !== memberToRemove.id),
    };

    persistCollabAccount(updatedAccount);
    if (editingMemberId === memberToRemove.id) {
      setEditingMemberId(null);
    }
    setMemberMessage(`${memberToRemove.name} removed from the team.`);
  };

  const handleStartEditMember = (member) => {
    if (!isTeamLeader) return;
    setEditingMemberId(member.id);
    setEditMemberForm({
      name: member.name || "",
      email: member.email || "",
      role: member.role || "",
    });
    setMemberMessage("");
  };

  const handleSaveMember = (member) => {
    if (!collabAccount || !isTeamLeader) return;
    const trimmedName = editMemberForm.name.trim();
    if (!trimmedName) {
      setMemberMessage("Member name cannot be empty.");
      return;
    }

    const currentMembers = Array.isArray(collabAccount.members)
      ? collabAccount.members
      : [];
    const updatedAccount = {
      ...collabAccount,
      members: currentMembers.map((m) =>
        m.id === member.id
          ? {
              ...m,
              name: trimmedName,
              email: editMemberForm.email.trim(),
              role: editMemberForm.role.trim() || "Member",
              isLeader: isLeaderMember(m),
            }
          : m
      ),
    };

    persistCollabAccount(updatedAccount);
    setEditingMemberId(null);
    setMemberMessage(`${trimmedName} updated successfully!`);
  };

  const handleCancelEditMember = () => {
    setEditingMemberId(null);
  };

  const handleToggleMemberEmailVerified = (member) => {
    if (!collabAccount || !isTeamLeader || !member.email?.trim()) return;
    const currentMembers = Array.isArray(collabAccount.members)
      ? collabAccount.members
      : [];
    const updatedAccount = {
      ...collabAccount,
      members: currentMembers.map((m) =>
        m.id === member.id ? { ...m, emailVerified: true } : m
      ),
    };
    persistCollabAccount(updatedAccount);
    setMemberMessage(`${member.email} marked as verified!`);
  };

  // Handle input changes
  const handleChange = (e) => {
    setEditProfile({
      ...editProfile,
      [e.target.name]: e.target.value,
    });
  };

  // Handle profile picture upload
  const handleImageUpload = (e) => {
    const file = e.target.files[0];

    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setMessage("Please select a valid image.");
      return;
    }

    const reader = new FileReader();

    reader.onloadend = () => {
      setEditProfile((prev) => ({
        ...prev,
        picture: reader.result,
      }));
    };

    reader.readAsDataURL(file);
  };

  // Enable editing
  const handleEdit = () => {
    setEditProfile({ ...profile });
    setIsEditing(true);
    setMessage("");
  };

  // Save profile
  const handleSave = (e) => {
    e.preventDefault();

    setProfile(editProfile);
    localStorage.setItem(
      "bugsenseProfile",
      JSON.stringify(editProfile)
    );

    setIsEditing(false);
    setMessage("Profile updated successfully!");
  };

  // Cancel editing
  const handleCancel = () => {
    setEditProfile({ ...profile });
    setIsEditing(false);
    setMessage("");
  };

  return (
    <div className="profile-page">

      {/* Page Heading */}
      <div className="page-heading">
        <div>
          <h1>Profile</h1>
          <p>View and manage your account information.</p>
        </div>

        {collabAccount && isTeamLeader && !isEditingTeam && (
          <button
            type="button"
            className="primary-button"
            onClick={handleEditTeam}
          >
            <Pencil size={16} />
            Edit Details
          </button>
        )}

        {!collabAccount && !isEditing && (
          <button
            className="primary-button"
            onClick={handleEdit}
          >
            <Pencil size={16} />
            Edit Profile
          </button>
        )}
      </div>

      {collabAccount ? (
        <>
          <div className="profile-card">
            <div className="profile-cover">
              <div className="profile-photo">
                {(isEditingTeam
                  ? editTeam.teamPicture
                  : collabAccount.teamPicture) ? (
                  <img
                    src={
                      isEditingTeam
                        ? editTeam.teamPicture
                        : collabAccount.teamPicture
                    }
                    alt="Team Profile"
                  />
                ) : (
                  <Users size={50} />
                )}
              </div>

              {isEditingTeam && isTeamLeader && (
                <label className="upload-photo">
                  <Camera size={15} />
                  Change Photo
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleTeamImageUpload}
                  />
                </label>
              )}

              <div className="profile-heading-info">
                <h2>{collabAccount.teamName || "Collaboration Team"}</h2>
                <p>{collabAccount.teamTitle || "Collaboration Account"}</p>
              </div>
            </div>

            <form className="profile-form" onSubmit={handleSaveTeam}>
              <div className="section-heading">
                <h3>Collaboration Account Information</h3>
                <p>Shared workspace details for your team.</p>
              </div>

              <div className="profile-fields">
                <div className="form-group">
                  <label>Collaboration / Team Name</label>
                  <input
                    type="text"
                    name="teamName"
                    value={
                      isEditingTeam
                        ? editTeam.teamName
                        : collabAccount.teamName || ""
                    }
                    onChange={handleTeamChange}
                    placeholder="Enter team name (optional)"
                    disabled={!isEditingTeam}
                  />
                </div>

                <div className="form-group">
                  <label>Team Title</label>
                  <input
                    type="text"
                    name="teamTitle"
                    value={
                      isEditingTeam
                        ? editTeam.teamTitle
                        : collabAccount.teamTitle || ""
                    }
                    onChange={handleTeamChange}
                    placeholder="Enter team title (optional)"
                    disabled={!isEditingTeam}
                  />
                </div>

                <div className="form-group">
                  <label>Leader / Manager Name</label>
                  <input
                    type="text"
                    value={collabAccount.leaderName || ""}
                    readOnly
                    disabled
                  />
                </div>

                <div className="form-group">
                  <label>Shared Username</label>
                  <input
                    type="text"
                    value={collabAccount.sharedUsername || ""}
                    readOnly
                    disabled
                  />
                </div>

                <div className="form-group" style={{ gridColumn: "1 / -1" }}>
                  <label>Team Description</label>
                  <textarea
                    name="teamDescription"
                    rows="4"
                    value={
                      isEditingTeam
                        ? editTeam.teamDescription
                        : collabAccount.teamDescription || ""
                    }
                    onChange={handleTeamChange}
                    placeholder="Describe your team (optional)..."
                    disabled={!isEditingTeam}
                  />
                </div>
              </div>

              {teamMessage && <div className="auth-message">{teamMessage}</div>}

              {isEditingTeam && isTeamLeader && (
                <div className="form-actions">
                  <button
                    type="button"
                    className="cancel-button"
                    onClick={handleCancelTeam}
                  >
                    <X size={16} />
                    Cancel
                  </button>

                  <button type="submit" className="primary-button">
                    <Save size={16} />
                    Save Changes
                  </button>
                </div>
              )}
            </form>
          </div>

          {isTeamLeader && (
            <div className="members-card">
              <div className="section-heading">
                <h3>
                  <UserPlus
                    size={18}
                    style={{ marginRight: 8, verticalAlign: "middle" }}
                  />
                  Add Team Member
                </h3>
              </div>

              <form className="invite-form" onSubmit={handleAddMember}>
                <input
                  type="text"
                  placeholder="Enter member name"
                  value={newMemberName}
                  onChange={(e) => {
                    setNewMemberName(e.target.value);
                    setMemberMessage("");
                  }}
                  required
                />
                <input
                  type="email"
                  placeholder="Member email (optional)"
                  value={newMemberEmail}
                  onChange={(e) => setNewMemberEmail(e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Role (e.g. Tester, QA, Developer)"
                  value={newMemberRole}
                  onChange={(e) => setNewMemberRole(e.target.value)}
                />
                <button type="submit" className="primary-button">
                  <UserPlus size={16} />
                  Add Member
                </button>
              </form>

              {memberMessage && (
                <div className="auth-message">{memberMessage}</div>
              )}
            </div>
          )}

          <div className="members-card">
            <div className="section-heading">
              <h3>
                <Users
                  size={18}
                  style={{ marginRight: 8, verticalAlign: "middle" }}
                />
                Team Members ({(collabAccount.members || []).length})
              </h3>
            </div>

            {(collabAccount.members || []).map((member) => {
              const memberIsLeader = isLeaderMember(member);
              const isRowEditing = editingMemberId === member.id;

              return (
                <div
                  className="member-row"
                  key={member.id}
                  style={isRowEditing ? { flexWrap: "wrap" } : undefined}
                >
                  <div className="member-avatar">
                    {(member.name || "M").charAt(0).toUpperCase()}
                  </div>

                  {isRowEditing ? (
                    <div
                      className="invite-form"
                      style={{ flex: 1, flexWrap: "wrap" }}
                    >
                      <input
                        type="text"
                        placeholder="Member name"
                        value={editMemberForm.name}
                        onChange={(e) =>
                          setEditMemberForm((prev) => ({
                            ...prev,
                            name: e.target.value,
                          }))
                        }
                        required
                      />
                      <input
                        type="email"
                        placeholder="Member email"
                        value={editMemberForm.email}
                        onChange={(e) =>
                          setEditMemberForm((prev) => ({
                            ...prev,
                            email: e.target.value,
                          }))
                        }
                      />
                      <input
                        type="text"
                        placeholder="Role (e.g. Tester, QA, Developer)"
                        value={editMemberForm.role}
                        onChange={(e) =>
                          setEditMemberForm((prev) => ({
                            ...prev,
                            role: e.target.value,
                          }))
                        }
                      />
                      <button
                        type="button"
                        className="primary-button"
                        onClick={() => handleSaveMember(member)}
                      >
                        <Save size={15} />
                        Save
                      </button>
                      <button
                        type="button"
                        className="cancel-button"
                        onClick={handleCancelEditMember}
                      >
                        <X size={15} />
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="member-info">
                        <strong>
                          {member.name}
                          {memberIsLeader ? " (Team Leader)" : ""}
                        </strong>
                        <span>
                          {member.email || "Team Member"}
                          {member.email
                            ? member.emailVerified
                              ? " · Verified"
                              : " · Unverified"
                            : ""}
                        </span>
                      </div>
                      <span className="member-role">
                        {member.role || "Developer"}
                      </span>
                      {isTeamLeader && (
                        <div style={{ display: "flex", gap: 8 }}>
                          {member.email && !member.emailVerified && (
                            <button
                              type="button"
                              className="primary-button"
                              style={{ padding: "7px 11px", fontSize: 12 }}
                              onClick={() =>
                                handleToggleMemberEmailVerified(member)
                              }
                            >
                              Verify Email
                            </button>
                          )}
                          <button
                            type="button"
                            className="cancel-button"
                            style={{
                              display: "inline-flex",
                              alignItems: "center",
                              gap: 5,
                              padding: "7px 11px",
                            }}
                            onClick={() => handleStartEditMember(member)}
                            title="Edit member"
                          >
                            <Pencil size={14} />
                            Edit
                          </button>

                          {!memberIsLeader && (
                            <button
                              type="button"
                              className="remove-member-button"
                              style={{
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 5,
                                padding: "7px 11px",
                                fontSize: 12,
                                fontWeight: 600,
                              }}
                              onClick={() => handleRemoveMember(member)}
                              title="Remove member"
                            >
                              <Trash2 size={14} />
                              Remove
                            </button>
                          )}
                        </div>
                      )}
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </>
      ) : (
        <>

      {/* Profile Card */}
      <div className="profile-card">

        {/* Profile Header */}
        <div className="profile-cover">

          <div className="profile-photo">
            {editProfile.picture ? (
              <img
                src={editProfile.picture}
                alt="Profile"
              />
            ) : (
              <UserCircle size={65} />
            )}
          </div>

          {isEditing && (
            <label className="upload-photo">
              <Camera size={15} />
              Change Photo
              <input
                type="file"
                accept="image/*"
                onChange={handleImageUpload}
              />
            </label>
          )}

          <div className="profile-heading-info">
            <h2>{profile.name}</h2>
            <p>{profile.role}</p>
          </div>

        </div>

        {/* Profile Form */}
        <form
          className="profile-form"
          onSubmit={handleSave}
        >

          <div className="section-heading">
            <h3>Personal Information</h3>
            <p>Manage your personal details.</p>
          </div>

          <div className="profile-fields">

            {/* Full Name */}
            <div className="form-group">
              <label>Full Name *</label>
              <input
                type="text"
                name="name"
                value={editProfile.name}
                onChange={handleChange}
                placeholder="Enter your full name"
                disabled={!isEditing}
                required
              />
            </div>

            {/* Email */}
            <div className="form-group">
              <label>Email Address *</label>
              <input
                type="email"
                name="email"
                value={editProfile.email}
                onChange={handleChange}
                placeholder="Enter your email"
                disabled={!isEditing}
                required
              />
            </div>

            {/* Role */}
            <div className="form-group">
              <label>Role</label>
              <input
                type="text"
                name="role"
                value={editProfile.role}
                onChange={handleChange}
                placeholder="Enter your role"
                disabled={!isEditing}
              />
            </div>

            {/* About Me */}
            <div className="form-group">
              <label>About Me</label>
              <textarea
                name="about"
                rows="4"
                value={editProfile.about}
                onChange={handleChange}
                placeholder="Write something about yourself..."
                disabled={!isEditing}
              />
            </div>

          </div>

          {/* Success Message */}
          {message && (
            <div className="auth-message">
              {message}
            </div>
          )}

          {/* Action Buttons */}
          {isEditing && (
            <div className="form-actions">

              <button
                type="button"
                className="cancel-button"
                onClick={handleCancel}
              >
                <X size={16} />
                Cancel
              </button>

              <button
                type="submit"
                className="primary-button"
              >
                <Save size={16} />
                Save Changes
              </button>

            </div>
          )}

        </form>
      </div>

      {/* Account Information */}
      <div className="profile-projects">
        <div className="section-heading">
          <h3>Account Information</h3>
        </div>

        <div className="profile-project-list">

          <div className="profile-project-item">
            <Mail size={19} />
            <strong>Email Address</strong>
            <span>{profile.email || "Not added yet"}</span>
          </div>

          <div className="profile-project-item">
            <Briefcase size={19} />
            <strong>Account Role</strong>
            <span>{profile.role || "Not added yet"}</span>
          </div>

        </div>
      </div>
        </>
      )}

    </div>
  );
}

export default Profile;
