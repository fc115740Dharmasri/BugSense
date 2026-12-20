
import React, { useState, useEffect } from "react";
import {
  UserCircle,
  Camera,
  Pencil,
  Save,
  X,
  Mail,
  Briefcase,
} from "lucide-react";
import "../styles/NewPages.css";

const defaultProfile = {
  name: "User",
  email: "",
  role: "Developer",
  about: "",
  picture: "",
};

function Profile() {
  const [profile, setProfile] = useState(defaultProfile);
  const [editProfile, setEditProfile] = useState(defaultProfile);
  const [isEditing, setIsEditing] = useState(false);
  const [message, setMessage] = useState("");

  // Load saved profile
  useEffect(() => {
    const savedProfile = localStorage.getItem("bugsenseProfile");

    if (savedProfile) {
      const data = JSON.parse(savedProfile);
      setProfile(data);
      setEditProfile(data);
    }
  }, []);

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
          <h1>My Profile</h1>
          <p>View and manage your account information.</p>
        </div>

        {!isEditing && (
          <button
            className="primary-button"
            onClick={handleEdit}
          >
            <Pencil size={16} />
            Edit Profile
          </button>
        )}
      </div>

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

    </div>
  );
}

export default Profile;
