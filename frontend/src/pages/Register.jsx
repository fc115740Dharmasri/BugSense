
import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Bug, User, Mail, Lock } from "lucide-react";
import "../styles/Style.css";


function Register() {
  const [form, setForm] = useState({
    username: "",
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [message, setMessage] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setMessage("");
  };

  const handleSubmit = (e) => {
    e.preventDefault();

    if (form.password !== form.confirmPassword) {
      setMessage("Passwords do not match.");
      return;
    }

    if (form.password.length < 8) {
      setMessage("Password must contain at least 8 characters.");
      return;
    }

    setMessage(
      "Form validation successful. Account creation requires backend integration."
    );
  };

  return (
    <div className="auth-page">
      <div className="auth-card register-card">
        <div className="auth-logo">
          <Bug size={28} />
        </div>

        <h1>Create Account</h1>
        <p className="auth-subtitle">
          Register to start using BugSense.
        </p>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username *</label>
            <div className="auth-input">
              <User size={17} />
              <input
                name="username"
                placeholder="Choose a username"
                value={form.username}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Full Name *</label>
            <div className="auth-input">
              <User size={17} />
              <input
                name="name"
                placeholder="Enter your full name"
                value={form.name}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Email *</label>
            <div className="auth-input">
              <Mail size={17} />
              <input
                type="email"
                name="email"
                placeholder="Enter your email"
                value={form.email}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Password *</label>
            <div className="auth-input">
              <Lock size={17} />
              <input
                type="password"
                name="password"
                placeholder="Create a password"
                value={form.password}
                onChange={handleChange}
                minLength={8}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Confirm Password *</label>
            <div className="auth-input">
              <Lock size={17} />
              <input
                type="password"
                name="confirmPassword"
                placeholder="Re-enter your password"
                value={form.confirmPassword}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          {message && <div className="auth-message">{message}</div>}

          <button type="submit" className="auth-button">
            Create Account
          </button>
        </form>

        <p className="auth-switch">
          Already have an account? <Link to="/login">Login</Link>
        </p>
      </div>
    </div>
  );
}

export default Register;
