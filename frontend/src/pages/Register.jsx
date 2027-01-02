import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Bug, User, Users, Mail, Lock, Eye, EyeOff } from "lucide-react";
import OtpVerificationStep from "../components/OtpVerificationStep";
import { apiRequest, sanitizeInternalPath } from "../api/client";
import "../styles/Style.css";

function Register() {
  const [searchParams] = useSearchParams();
  const nextParam = sanitizeInternalPath(searchParams.get("next"), "");

  const [accountType, setAccountType] = useState("single");

  const [form, setForm] = useState({
    username: "",
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [collabForm, setCollabForm] = useState({
    teamName: "",
    leaderName: "",
    leaderEmail: "",
    leaderUsername: "",
    leaderPassword: "",
    confirmLeaderPassword: "",
    sharedUsername: "",
    sharedPassword: "",
    confirmPassword: "",
  });

  const [message, setMessage] = useState("");
  const [registered, setRegistered] = useState(false);
  const [visibleFields, setVisibleFields] = useState({});

  const [otpStep, setOtpStep] = useState(false);
  const [otpEmail, setOtpEmail] = useState("");
  const [devOtp, setDevOtp] = useState("");
  const [otpInput, setOtpInput] = useState("");
  const [otpMessage, setOtpMessage] = useState("");
  const [pendingAccountType, setPendingAccountType] = useState("single");
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);

  const toggleVisibility = (field) => {
    setVisibleFields((prev) => ({ ...prev, [field]: !prev[field] }));
  };

  const renderToggleButton = (field, label) => (
    <button
      type="button"
      onClick={() => toggleVisibility(field)}
      aria-label={visibleFields[field] ? `Hide ${label}` : `Show ${label}`}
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
      {visibleFields[field] ? <EyeOff size={17} /> : <Eye size={17} />}
    </button>
  );

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setMessage("");
    setRegistered(false);
  };

  const handleCollabChange = (e) => {
    setCollabForm({ ...collabForm, [e.target.name]: e.target.value });
    setMessage("");
    setRegistered(false);
  };

  const requestRegistrationOtp = async (type) => {
    const isCollab = type === "collaboration";
    const email = (isCollab ? collabForm.leaderEmail : form.email).trim();
    const payload = isCollab
      ? {
          email,
          purpose: "collab_leader_register",
          leader_username: collabForm.leaderUsername.trim(),
          shared_username: collabForm.sharedUsername.trim(),
        }
      : {
          email,
          purpose: "single_register",
          username: form.username.trim(),
        };

    const res = await apiRequest("/api/auth/otp/send", {
      method: "POST",
      auth: false,
      body: payload,
    });
    setOtpEmail(res?.email || email);
    setDevOtp(res?.dev_otp || "");
    setPendingAccountType(type);
    setOtpInput("");
    setOtpMessage("");
    setMessage("");
    setOtpStep(true);
  };

  const handleResendOtp = async () => {
    setResending(true);
    setOtpMessage("");
    try {
      await requestRegistrationOtp(pendingAccountType);
      setOtpMessage("A new 6-digit verification code has been sent.");
    } catch (err) {
      setOtpMessage(err.message || "Unable to resend OTP.");
    } finally {
      setResending(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    setOtpMessage("");

    if (otpInput.trim().length !== 6) {
      setOtpMessage("Please enter the 6-digit verification code.");
      return;
    }

    setSubmitting(true);
    try {
      if (pendingAccountType === "collaboration") {
        const res = await apiRequest("/api/auth/register/collaboration", {
          method: "POST",
          auth: false,
          body: {
            team_name: collabForm.teamName.trim(),
            leader_name: collabForm.leaderName.trim(),
            leader_email: collabForm.leaderEmail.trim(),
            leader_username: collabForm.leaderUsername.trim(),
            leader_password: collabForm.leaderPassword,
            confirm_leader_password: collabForm.confirmLeaderPassword,
            shared_username: collabForm.sharedUsername.trim(),
            shared_password: collabForm.sharedPassword,
            confirm_password: collabForm.confirmPassword,
            otp: otpInput.trim(),
          },
        });
        setOtpStep(false);
        setDevOtp("");
        setRegistered(true);
        setMessage(
          res?.message ||
            "Leader email verified and collaboration account created. You can now log in."
        );
        return;
      }

      const res = await apiRequest("/api/auth/register", {
        method: "POST",
        auth: false,
        body: {
          username: form.username.trim(),
          full_name: form.name.trim(),
          email: form.email.trim(),
          password: form.password,
          confirm_password: form.confirmPassword,
          otp: otpInput.trim(),
        },
      });
      setOtpStep(false);
      setDevOtp("");
      setRegistered(true);
      setMessage(
        res?.message ||
          "Email verified and account created. You can now log in."
      );
    } catch (err) {
      setOtpMessage(err.message || "Verification failed. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setRegistered(false);

    if (accountType === "collaboration") {
      if (!collabForm.leaderEmail.trim()) {
        setMessage("Please enter the team leader email address.");
        return;
      }

      if (collabForm.leaderPassword.length < 8) {
        setMessage("Leader password must contain at least 8 characters.");
        return;
      }

      if (collabForm.leaderPassword !== collabForm.confirmLeaderPassword) {
        setMessage("Leader passwords do not match.");
        return;
      }

      if (collabForm.sharedPassword !== collabForm.confirmPassword) {
        setMessage("Shared passwords do not match.");
        return;
      }

      if (collabForm.sharedPassword.length < 8) {
        setMessage("Shared password must contain at least 8 characters.");
        return;
      }

      const trimmedLeaderUsername = collabForm.leaderUsername.trim();
      const trimmedSharedUsername = collabForm.sharedUsername.trim();

      if (
        trimmedLeaderUsername.toLowerCase() ===
        trimmedSharedUsername.toLowerCase()
      ) {
        setMessage("Leader username and shared username must be different.");
        return;
      }

      setSubmitting(true);
      try {
        await requestRegistrationOtp("collaboration");
      } catch (err) {
        setMessage(err.message || "Unable to send verification code.");
      } finally {
        setSubmitting(false);
      }
      return;
    }

    if (form.password !== form.confirmPassword) {
      setMessage("Passwords do not match.");
      return;
    }

    if (form.password.length < 8) {
      setMessage("Password must contain at least 8 characters.");
      return;
    }

    setSubmitting(true);
    try {
      await requestRegistrationOtp("single");
    } catch (err) {
      setMessage(err.message || "Unable to send verification code.");
    } finally {
      setSubmitting(false);
    }
  };

  const loginLink = nextParam
    ? `/login?next=${encodeURIComponent(nextParam)}`
    : "/login";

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

        {otpStep ? (
          <OtpVerificationStep
            email={otpEmail}
            devOtp={devOtp}
            otpInput={otpInput}
            onOtpChange={(val) => {
              setOtpInput(val);
              setOtpMessage("");
            }}
            onVerify={handleVerifyOtp}
            onResend={handleResendOtp}
            onBack={() => {
              setOtpStep(false);
              setOtpMessage("");
            }}
            message={otpMessage}
            submitting={submitting}
            resending={resending}
            submitLabel={
              pendingAccountType === "collaboration"
                ? "Verify & Create Collaboration"
                : "Verify & Create Account"
            }
          />
        ) : (
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Account Type *</label>
            <div style={{ display: "flex", gap: 10 }}>
              <button
                type="button"
                className={
                  accountType === "single" ? "primary-button" : "cancel-button"
                }
                style={{ flex: 1 }}
                onClick={() => {
                  setAccountType("single");
                  setMessage("");
                  setRegistered(false);
                }}
              >
                <User size={15} />
                Single User
              </button>
              <button
                type="button"
                className={
                  accountType === "collaboration"
                    ? "primary-button"
                    : "cancel-button"
                }
                style={{ flex: 1 }}
                onClick={() => {
                  setAccountType("collaboration");
                  setMessage("");
                  setRegistered(false);
                }}
              >
                <Users size={15} />
                Collaboration Account
              </button>
            </div>
          </div>

          {accountType === "collaboration" ? (
            <>
              <div className="form-group">
                <label>Team / Collaboration Name *</label>
                <div className="auth-input">
                  <Users size={17} />
                  <input
                    name="teamName"
                    placeholder="Enter team or collaboration name"
                    value={collabForm.teamName}
                    onChange={handleCollabChange}
                    required
                  />
                </div>
              </div>

              <div
                style={{
                  borderTop: "1px solid #edf0f5",
                  margin: "24px 0 18px",
                  paddingTop: 18,
                  fontSize: 12,
                  fontWeight: 700,
                  color: "#4f46e5",
                  letterSpacing: 0.4,
                  textTransform: "uppercase",
                }}
              >
                Leader Account Details
              </div>

              <div className="form-group">
                <label>Leader / Manager Name *</label>
                <div className="auth-input">
                  <User size={17} />
                  <input
                    name="leaderName"
                    placeholder="Enter leader or manager name"
                    value={collabForm.leaderName}
                    onChange={handleCollabChange}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Leader Email *</label>
                <div className="auth-input">
                  <Mail size={17} />
                  <input
                    type="email"
                    name="leaderEmail"
                    placeholder="Enter leader email address"
                    value={collabForm.leaderEmail}
                    onChange={handleCollabChange}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Leader Username *</label>
                <div className="auth-input">
                  <User size={17} />
                  <input
                    name="leaderUsername"
                    placeholder="Choose a leader username"
                    value={collabForm.leaderUsername}
                    onChange={handleCollabChange}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Leader Password *</label>
                <div className="auth-input">
                  <Lock size={17} />
                  <input
                    type={visibleFields.leaderPassword ? "text" : "password"}
                    name="leaderPassword"
                    placeholder="Create a leader password"
                    value={collabForm.leaderPassword}
                    onChange={handleCollabChange}
                    minLength={8}
                    required
                  />
                  {renderToggleButton("leaderPassword", "leader password")}
                </div>
              </div>

              <div className="form-group">
                <label>Confirm Leader Password *</label>
                <div className="auth-input">
                  <Lock size={17} />
                  <input
                    type={
                      visibleFields.confirmLeaderPassword ? "text" : "password"
                    }
                    name="confirmLeaderPassword"
                    placeholder="Re-enter the leader password"
                    value={collabForm.confirmLeaderPassword}
                    onChange={handleCollabChange}
                    required
                  />
                  {renderToggleButton(
                    "confirmLeaderPassword",
                    "confirm leader password"
                  )}
                </div>
              </div>

              <div
                style={{
                  borderTop: "1px solid #edf0f5",
                  margin: "24px 0 18px",
                  paddingTop: 18,
                  fontSize: 12,
                  fontWeight: 700,
                  color: "#4f46e5",
                  letterSpacing: 0.4,
                  textTransform: "uppercase",
                }}
              >
                Shared Collaboration Account Details
              </div>

              <div className="form-group">
                <label>Shared Username *</label>
                <div className="auth-input">
                  <User size={17} />
                  <input
                    name="sharedUsername"
                    placeholder="Choose a shared username"
                    value={collabForm.sharedUsername}
                    onChange={handleCollabChange}
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Shared Password *</label>
                <div className="auth-input">
                  <Lock size={17} />
                  <input
                    type={visibleFields.sharedPassword ? "text" : "password"}
                    name="sharedPassword"
                    placeholder="Create a shared password"
                    value={collabForm.sharedPassword}
                    onChange={handleCollabChange}
                    minLength={8}
                    required
                  />
                  {renderToggleButton("sharedPassword", "shared password")}
                </div>
              </div>

              <div className="form-group">
                <label>Confirm Password *</label>
                <div className="auth-input">
                  <Lock size={17} />
                  <input
                    type={
                      visibleFields.confirmSharedPassword ? "text" : "password"
                    }
                    name="confirmPassword"
                    placeholder="Re-enter the shared password"
                    value={collabForm.confirmPassword}
                    onChange={handleCollabChange}
                    required
                  />
                  {renderToggleButton(
                    "confirmSharedPassword",
                    "confirm shared password"
                  )}
                </div>
              </div>
            </>
          ) : (
            <>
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
                    type={visibleFields.password ? "text" : "password"}
                    name="password"
                    placeholder="Create a password"
                    value={form.password}
                    onChange={handleChange}
                    minLength={8}
                    required
                  />
                  {renderToggleButton("password", "password")}
                </div>
              </div>

              <div className="form-group">
                <label>Confirm Password *</label>
                <div className="auth-input">
                  <Lock size={17} />
                  <input
                    type={visibleFields.confirmPassword ? "text" : "password"}
                    name="confirmPassword"
                    placeholder="Re-enter your password"
                    value={form.confirmPassword}
                    onChange={handleChange}
                    required
                  />
                  {renderToggleButton("confirmPassword", "confirm password")}
                </div>
              </div>
            </>
          )}

          {message && (
            <div className="auth-message">
              {message}
              {registered && (
                <>
                  {" "}
                  <Link to={loginLink} style={{ fontWeight: 700 }}>
                    Go to Login
                  </Link>
                </>
              )}
            </div>
          )}

          <button type="submit" className="auth-button" disabled={submitting}>
            {submitting
              ? "Sending Verification Code..."
              : "Continue to Email Verification"}
          </button>
        </form>
        )}

        <p className="auth-switch">
          Already have an account? <Link to={loginLink}>Login</Link>
        </p>
      </div>
    </div>
  );
}

export default Register;
