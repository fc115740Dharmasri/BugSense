import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Bug, Lock, KeyRound, Eye, EyeOff } from "lucide-react";
import { apiRequest } from "../api/client";
import "../styles/Style.css";
import "../styles/NewPages.css";

function ResetPassword() {
  const [searchParams] = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [token, setToken] = useState(initialToken);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [completed, setCompleted] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    if (!token.trim()) {
      setMessage("Reset token is missing. Please open the link from your email.");
      return;
    }
    if (password.length < 8) {
      setMessage("Password must contain at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setMessage("Password and Confirm Password do not match.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/reset-password", {
        method: "POST",
        auth: false,
        body: {
          token: token.trim(),
          password,
          confirm_password: confirmPassword,
        },
      });
      setMessage(res?.message || "Password changed. Please log in.");
      setCompleted(true);
    } catch (err) {
      setMessage(err.message || "Unable to reset password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-logo">
          <Bug size={28} />
        </div>

        <h1>Reset Password</h1>
        <p className="auth-subtitle">
          Choose a new password for your BugSense account.
        </p>

        {completed ? (
          <div>
            <div className="auth-message">{message}</div>
            <Link
              to="/login"
              className="auth-button"
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                textDecoration: "none",
              }}
            >
              Continue to Login
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            {!initialToken && (
              <div className="form-group">
                <label>Reset Token *</label>
                <div className="auth-input">
                  <KeyRound size={17} />
                  <input
                    type="text"
                    placeholder="Paste your password reset token"
                    value={token}
                    onChange={(e) => setToken(e.target.value)}
                    required
                  />
                </div>
              </div>
            )}

            <div className="form-group">
              <label>New Password *</label>
              <div className="auth-input">
                <Lock size={17} />
                <input
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter a new password (min 8 characters)"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  minLength={8}
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  style={{
                    background: "transparent",
                    border: "none",
                    color: "#94a3b8",
                    display: "inline-flex",
                    alignItems: "center",
                    padding: 0,
                    cursor: "pointer",
                  }}
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </div>

            <div className="form-group">
              <label>Confirm New Password *</label>
              <div className="auth-input">
                <Lock size={17} />
                <input
                  type={showConfirm ? "text" : "password"}
                  placeholder="Re-enter your new password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm((prev) => !prev)}
                  aria-label={
                    showConfirm
                      ? "Hide confirm password"
                      : "Show confirm password"
                  }
                  style={{
                    background: "transparent",
                    border: "none",
                    color: "#94a3b8",
                    display: "inline-flex",
                    alignItems: "center",
                    padding: 0,
                    cursor: "pointer",
                  }}
                >
                  {showConfirm ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </div>

            {message && <div className="auth-message">{message}</div>}

            <button
              type="submit"
              className="auth-button"
              disabled={submitting}
            >
              {submitting ? "Updating Password..." : "Reset Password"}
            </button>
          </form>
        )}

        <p className="auth-switch">
          Remembered your password? <Link to="/login">Back to Login</Link>
        </p>
      </div>
    </div>
  );
}

export default ResetPassword;
