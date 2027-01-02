import { useState, useEffect, useCallback } from "react";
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
import {
  apiRequest,
  getCachedAccount,
  refreshCurrentAccount,
  sanitizeAvatarUrl,
  saveCachedAccount,
} from "../api/client";
import "../styles/NewPages.css";

const emptyProfile = {
  name: "",
  email: "",
  role: "",
  about: "",
  picture: "",
};

const MAX_AVATAR_BYTES = 2 * 1024 * 1024;

function isLeaderMember(member) {
  if (!member) return false;
  if (member.isLeader === true) return true;
  return String(member.role || "").toLowerCase().includes("leader");
}

function mapUserToProfile(data) {
  return {
    name: data?.full_name || data?.name || "",
    email: data?.email || "",
    role: data?.role || "",
    about: data?.about_me ?? data?.about ?? "",
    picture: data?.profile_picture_url || data?.picture || "",
  };
}

function Profile() {
  const cached = getCachedAccount();
  const [loading, setLoading] = useState(true);

  const [profile, setProfile] = useState(emptyProfile);
  const [editProfile, setEditProfile] = useState(emptyProfile);
  const [pendingAvatarFile, setPendingAvatarFile] = useState(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [message, setMessage] = useState("");

  const [collabAccount, setCollabAccount] = useState(
    cached?.accountType === "collaboration" ? cached : null
  );
  const [isEditingTeam, setIsEditingTeam] = useState(false);
  const [editTeam, setEditTeam] = useState({
    teamName: "",
    teamTitle: "",
    teamDescription: "",
    teamPicture: "",
  });
  const [pendingTeamFile, setPendingTeamFile] = useState(null);
  const [savingTeam, setSavingTeam] = useState(false);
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
  const [memberBusy, setMemberBusy] = useState(false);
  const [memberMessage, setMemberMessage] = useState("");

  const isTeamLeader = collabAccount?.isTeamLeader === true;

  const syncCollabState = useCallback((updatedAccount) => {
    setCollabAccount(updatedAccount);
    saveCachedAccount(updatedAccount);
  }, []);

  useEffect(() => {
    let active = true;
    async function loadProfile() {
      setLoading(true);
      try {
        const me = await refreshCurrentAccount();
        if (!active || !me) return;

        if (me.accountType === "collaboration") {
          const teamData = await apiRequest("/api/collaboration/profile");
          if (active) {
            syncCollabState(teamData);
          }
        } else {
          const userData = await apiRequest("/api/profile");
          if (active) {
            setCollabAccount(null);
            const mapped = mapUserToProfile(userData);
            setProfile(mapped);
            setEditProfile(mapped);
          }
        }
      } catch (err) {
        if (active) {
          setMessage(err.message || "Unable to load profile.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    loadProfile();
    return () => {
      active = false;
    };
  }, [syncCollabState]);

  const handleEditTeam = () => {
    if (!collabAccount || !isTeamLeader) return;
    setEditTeam({
      teamName: collabAccount.teamName || "",
      teamTitle: collabAccount.teamTitle || "",
      teamDescription: collabAccount.teamDescription || "",
      teamPicture: collabAccount.teamPicture || "",
    });
    setPendingTeamFile(null);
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
      setTeamMessage("Please select a valid image (PNG, JPEG, or WEBP).");
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      setTeamMessage("Picture must be 2 MB or smaller.");
      return;
    }

    setPendingTeamFile(file);
    const reader = new FileReader();
    reader.onloadend = () => {
      setEditTeam((prev) => ({
        ...prev,
        teamPicture: reader.result,
      }));
    };
    reader.readAsDataURL(file);
    setTeamMessage("");
  };

  const handleSaveTeam = async (e) => {
    e.preventDefault();
    if (!collabAccount || !isTeamLeader) return;

    setSavingTeam(true);
    setTeamMessage("");
    try {
      if (pendingTeamFile) {
        const formData = new FormData();
        formData.append("file", pendingTeamFile);
        await apiRequest("/api/collaboration/avatar", {
          method: "POST",
          body: formData,
        });
      }

      const updated = await apiRequest("/api/collaboration/profile", {
        method: "PUT",
        body: {
          team_name: editTeam.teamName.trim(),
          team_title: editTeam.teamTitle.trim(),
          team_description: editTeam.teamDescription.trim(),
        },
      });
      syncCollabState(updated);
      setPendingTeamFile(null);
      setIsEditingTeam(false);
      setTeamMessage("Team details updated successfully!");
    } catch (err) {
      setTeamMessage(err.message || "Failed to update team details.");
    } finally {
      setSavingTeam(false);
    }
  };

  const handleCancelTeam = () => {
    setPendingTeamFile(null);
    setIsEditingTeam(false);
    setTeamMessage("");
  };

  const handleAddMember = async (e) => {
    e.preventDefault();
    if (!collabAccount || !isTeamLeader) return;
    const trimmedName = newMemberName.trim();
    const trimmedEmail = newMemberEmail.trim();
    if (!trimmedName) return;

    setMemberBusy(true);
    setMemberMessage("");
    try {
      const updated = await apiRequest("/api/collaboration/members", {
        method: "POST",
        body: {
          name: trimmedName,
          email: trimmedEmail || null,
          role: newMemberRole.trim() || "Member",
        },
      });
      syncCollabState(updated);
      setNewMemberName("");
      setNewMemberEmail("");
      setNewMemberRole("");
      setMemberMessage(`${trimmedName} added to the team!`);
    } catch (err) {
      setMemberMessage(err.message || "Failed to add team member.");
    } finally {
      setMemberBusy(false);
    }
  };

  const handleRemoveMember = async (memberToRemove) => {
    if (!collabAccount || !isTeamLeader || isLeaderMember(memberToRemove)) {
      return;
    }

    setMemberBusy(true);
    setMemberMessage("");
    try {
      const updated = await apiRequest(
        `/api/collaboration/members/${memberToRemove.id}`,
        { method: "DELETE" }
      );
      syncCollabState(updated);
      if (editingMemberId === memberToRemove.id) {
        setEditingMemberId(null);
      }
      setMemberMessage(`${memberToRemove.name} removed from the team.`);
    } catch (err) {
      setMemberMessage(err.message || "Failed to remove team member.");
    } finally {
      setMemberBusy(false);
    }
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

  const handleSaveMember = async (member) => {
    if (!collabAccount || !isTeamLeader) return;
    const trimmedName = editMemberForm.name.trim();
    if (!trimmedName) {
      setMemberMessage("Member name cannot be empty.");
      return;
    }

    setMemberBusy(true);
    setMemberMessage("");
    try {
      const updated = await apiRequest(
        `/api/collaboration/members/${member.id}`,
        {
          method: "PUT",
          body: {
            name: trimmedName,
            email: editMemberForm.email.trim() || null,
            role: editMemberForm.role.trim() || "Member",
          },
        }
      );
      syncCollabState(updated);
      setEditingMemberId(null);
      setMemberMessage(`${trimmedName} updated successfully!`);
    } catch (err) {
      setMemberMessage(err.message || "Failed to update team member.");
    } finally {
      setMemberBusy(false);
    }
  };

  const handleCancelEditMember = () => {
    setEditingMemberId(null);
  };

  const handleToggleMemberEmailVerified = async (member) => {
    if (!collabAccount || !isTeamLeader || !member.email?.trim()) return;
    setMemberBusy(true);
    setMemberMessage("");
    try {
      const updated = await apiRequest(
        `/api/collaboration/members/${member.id}/verify-email`,
        { method: "POST" }
      );
      syncCollabState(updated);
      setMemberMessage(`${member.email} marked as verified!`);
    } catch (err) {
      setMemberMessage(err.message || "Failed to verify member email.");
    } finally {
      setMemberBusy(false);
    }
  };

  const handleChange = (e) => {
    setEditProfile({
      ...editProfile,
      [e.target.name]: e.target.value,
    });
  };

  const handleImageUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setMessage("Please select a valid image (PNG, JPEG, or WEBP).");
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      setMessage("Picture must be 2 MB or smaller.");
      return;
    }

    setPendingAvatarFile(file);
    const reader = new FileReader();
    reader.onloadend = () => {
      setEditProfile((prev) => ({
        ...prev,
        picture: reader.result,
      }));
    };
    reader.readAsDataURL(file);
    setMessage("");
  };

  const handleEdit = () => {
    setEditProfile({ ...profile });
    setPendingAvatarFile(null);
    setCurrentPassword("");
    setIsEditing(true);
    setMessage("");
  };

  const emailChanged =
    isEditing &&
    editProfile.email.trim().toLowerCase() !==
      profile.email.trim().toLowerCase();

  const handleSave = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    setMessage("");
    try {
      let uploadedUrl = profile.picture;
      if (pendingAvatarFile) {
        const formData = new FormData();
        formData.append("file", pendingAvatarFile);
        const picRes = await apiRequest("/api/profile/picture", {
          method: "POST",
          body: formData,
        });
        uploadedUrl = picRes?.profile_picture_url || uploadedUrl;
      }

      const payload = {
        full_name: editProfile.name.trim(),
        email: editProfile.email.trim(),
        role: editProfile.role.trim() || "Developer",
        about_me: editProfile.about,
      };
      if (emailChanged) {
        payload.current_password = currentPassword;
      }

      const updatedUser = await apiRequest("/api/profile", {
        method: "PUT",
        body: payload,
      });

      const mapped = mapUserToProfile({
        ...updatedUser,
        profile_picture_url: updatedUser?.profile_picture_url || uploadedUrl,
      });
      setProfile(mapped);
      setEditProfile(mapped);
      setPendingAvatarFile(null);
      setCurrentPassword("");
      setIsEditing(false);
      await refreshCurrentAccount();
      setMessage("Profile updated successfully!");
    } catch (err) {
      setMessage(err.message || "Failed to update profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleCancel = () => {
    setEditProfile({ ...profile });
    setPendingAvatarFile(null);
    setCurrentPassword("");
    setIsEditing(false);
    setMessage("");
  };

  if (loading && !collabAccount && !profile.email) {
    return (
      <div className="profile-page">
        <div className="page-heading">
          <div>
            <h1>Profile</h1>
            <p>Loading your account information...</p>
          </div>
        </div>
      </div>
    );
  }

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
                {sanitizeAvatarUrl(
                  isEditingTeam
                    ? editTeam.teamPicture
                    : collabAccount.teamPicture
                ) ? (
                  <img
                    src={sanitizeAvatarUrl(
                      isEditingTeam
                        ? editTeam.teamPicture
                        : collabAccount.teamPicture
                    )}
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
                    accept="image/png,image/jpeg,image/webp"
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
                    disabled={savingTeam}
                  >
                    <X size={16} />
                    Cancel
                  </button>

                  <button
                    type="submit"
                    className="primary-button"
                    disabled={savingTeam}
                  >
                    <Save size={16} />
                    {savingTeam ? "Saving..." : "Save Changes"}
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
                <button
                  type="submit"
                  className="primary-button"
                  disabled={memberBusy}
                >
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
                        disabled={memberBusy}
                        onClick={() => handleSaveMember(member)}
                      >
                        <Save size={15} />
                        Save
                      </button>
                      <button
                        type="button"
                        className="cancel-button"
                        disabled={memberBusy}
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
                              disabled={memberBusy}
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
                            disabled={memberBusy}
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
                              disabled={memberBusy}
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
            {sanitizeAvatarUrl(isEditing ? editProfile.picture : profile.picture) ? (
              <img
                src={sanitizeAvatarUrl(isEditing ? editProfile.picture : profile.picture)}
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
                accept="image/png,image/jpeg,image/webp"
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

            {emailChanged && (
              <div className="form-group">
                <label>Current Password * (required to change email)</label>
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Enter your current password"
                  required
                />
              </div>
            )}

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

          {/* Success / Error Message */}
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
                disabled={savingProfile}
              >
                <X size={16} />
                Cancel
              </button>

              <button
                type="submit"
                className="primary-button"
                disabled={savingProfile}
              >
                <Save size={16} />
                {savingProfile ? "Saving..." : "Save Changes"}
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
