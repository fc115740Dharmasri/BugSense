import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Bug, Lock, User, Mail, Eye, EyeOff } from "lucide-react";
import OtpVerificationStep from "../components/OtpVerificationStep";
import { apiRequest, saveCachedAccount, setAuthToken } from "../api/client";
import "../styles/Style.css";
import "../styles/NewPages.css";

function getSafeNextPath(raw) {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//")) {
    return "/dashboard";
  }
  return raw;
}

function Login() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const nextPath = getSafeNextPath(searchParams.get("next"));

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Shared collaboration 3-step login + forgot password state
  // "credentials" | "email" | "otp" | "forgot"
  const [sharedStep, setSharedStep] = useState("credentials");
  const [challengeToken, setChallengeToken] = useState("");
  const [memberEmail, setMemberEmail] = useState("");
  const [devOtp, setDevOtp] = useState("");
  const [otpInput, setOtpInput] = useState("");
  const [otpMessage, setOtpMessage] = useState("");
  const [resending, setResending] = useState(false);

  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotMessage, setForgotMessage] = useState("");
  const [devResetToken, setDevResetToken] = useState("");

  const requestSharedOtp = async () => {
    const trimmedEmail = memberEmail.trim();
    if (!trimmedEmail || !challengeToken) {
      setOtpMessage("Please enter your team member email address.");
      return false;
    }
    const res = await apiRequest("/api/auth/login/shared/request-otp", {
      method: "POST",
      auth: false,
      skipAuthClear: true,
      body: {
        challenge_token: challengeToken,
        member_email: trimmedEmail,
      },
    });
    setDevOtp(res?.dev_otp || "");
    setOtpInput("");
    setSharedStep("otp");
    return true;
  };

  const handleVerifyMemberEmail = async (e) => {
    e.preventDefault();
    setOtpMessage("");
    setSubmitting(true);
    try {
      await requestSharedOtp();
    } catch (err) {
      setOtpMessage(err.message || "Unable to verify team member email.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleResendSharedOtp = async () => {
    setResending(true);
    setOtpMessage("");
    try {
      await requestSharedOtp();
      setOtpMessage("A new 6-digit verification code has been sent.");
    } catch (err) {
      setOtpMessage(err.message || "Unable to resend OTP.");
    } finally {
      setResending(false);
    }
  };

  const handleVerifySharedOtp = async (e) => {
    e.preventDefault();
    setOtpMessage("");
    if (otpInput.trim().length !== 6) {
      setOtpMessage("Please enter the 6-digit verification code.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/login/shared/verify-otp", {
        method: "POST",
        auth: false,
        skipAuthClear: true,
        body: {
          challenge_token: challengeToken,
          member_email: memberEmail.trim(),
          otp: otpInput.trim(),
        },
      });
      setAuthToken(res.access_token);
      saveCachedAccount(res.account);
      navigate(nextPath, { replace: true });
    } catch (err) {
      setOtpMessage(err.message || "Invalid OTP. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgotSubmit = async (e) => {
    e.preventDefault();
    setForgotMessage("");
    setDevResetToken("");
    if (!forgotEmail.trim()) {
      setForgotMessage("Please enter your registered email address.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/forgot-password", {
        method: "POST",
        auth: false,
        body: { email: forgotEmail.trim() },
      });
      setForgotMessage(
        res?.message || "If that email is registered, a reset link has been sent."
      );
      if (res?.dev_reset_token) {
        setDevResetToken(res.dev_reset_token);
      }
    } catch (err) {
      setForgotMessage(err.message || "Unable to process password reset request.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    const trimmedUsername = username.trim();
    if (!trimmedUsername || !password) {
      setMessage("Please enter your username and password.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiRequest("/api/auth/login", {
        method: "POST",
        auth: false,
        skipAuthClear: true,
        body: { username: trimmedUsername, password },
      });

      if (res?.step === "member_email") {
        setChallengeToken(res.challenge_token || "");
        setMemberEmail("");
        setOtpMessage("");
        setDevOtp("");
        setSharedStep("email");
        return;
      }

      if (res?.access_token) {
        setAuthToken(res.access_token);
        saveCachedAccount(res.account || res.user);
        navigate(nextPath, { replace: true });
        return;
      }

      setMessage("Unexpected login response from server.");
    } catch (err) {
      setMessage(err.message || "Invalid username or password.");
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

        <h1>Welcome Back!</h1>
        <p className="auth-subtitle">
          Login to continue to your BugSense account.
        </p>

        {sharedStep === "forgot" ? (
          <form onSubmit={handleForgotSubmit}>
            <div className="auth-message">
              Enter your registered email address to receive a password reset
              link.
            </div>

            <div className="form-group">
              <label>Email Address *</label>
              <div className="auth-input">
                <Mail size={17} />
                <input
                  type="email"
                  placeholder="Enter your registered email"
                  value={forgotEmail}
                  onChange={(e) => {
                    setForgotEmail(e.target.value);
                    setForgotMessage("");
                  }}
                  required
                />
              </div>
            </div>

            {forgotMessage && (
              <div className="auth-message">
                {forgotMessage}
                {devResetToken && (
                  <>
                    <br />
                    <Link
                      to={`/reset-password?token=${encodeURIComponent(devResetToken)}`}
                      style={{ fontWeight: 700 }}
                    >
                      Open Dev Password Reset Page
                    </Link>
                  </>
                )}
              </div>
            )}

            <button
              type="submit"
              className="auth-button"
              disabled={submitting}
            >
              {submitting ? "Sending Reset Link..." : "Send Reset Link"}
            </button>

            <button
              type="button"
              className="cancel-button"
              style={{ width: "100%", marginTop: 10 }}
              onClick={() => {
                setSharedStep("credentials");
                setForgotMessage("");
                setDevResetToken("");
              }}
            >
              Back to Login
            </button>
          </form>
        ) : sharedStep === "email" ? (
          <form onSubmit={handleVerifyMemberEmail}>
            <div className="auth-message">
              Shared account login requires verification with an authorized and
              verified team member email address.
            </div>

            <div className="form-group">
              <label>Authorized Team Member Email *</label>
              <div className="auth-input">
                <Mail size={17} />
                <input
                  type="email"
                  placeholder="Enter your registered team email"
                  value={memberEmail}
                  onChange={(e) => {
                    setMemberEmail(e.target.value);
                    setOtpMessage("");
                  }}
                  required
                />
              </div>
            </div>

            {otpMessage && <div className="auth-message">{otpMessage}</div>}

            <button
              type="submit"
              className="auth-button"
              disabled={submitting}
            >
              {submitting ? "Sending OTP..." : "Send OTP"}
            </button>

            <button
              type="button"
              className="cancel-button"
              style={{ width: "100%", marginTop: 10 }}
              onClick={() => {
                setSharedStep("credentials");
                setOtpMessage("");
                setChallengeToken("");
              }}
            >
              Back to Login
            </button>
          </form>
        ) : sharedStep === "otp" ? (
          <OtpVerificationStep
            email={memberEmail}
            devOtp={devOtp}
            otpInput={otpInput}
            onOtpChange={(val) => {
              setOtpInput(val);
              setOtpMessage("");
            }}
            onVerify={handleVerifySharedOtp}
            onResend={handleResendSharedOtp}
            onBack={() => {
              setSharedStep("email");
              setOtpMessage("");
            }}
            message={otpMessage}
            submitting={submitting}
            resending={resending}
            submitLabel="Verify OTP & Join Team"
          />
        ) : (
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username *</label>
            <div className="auth-input">
              <User size={17} />
              <input
                type="text"
                placeholder="Enter your username"
                value={username}
                onChange={(e) => {
                  setUsername(e.target.value);
                  setMessage("");
                }}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label>Password *</label>
            <div className="auth-input">
              <Lock size={17} />
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  setMessage("");
                }}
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

          <div className="forgot-password">
            <a
              href="#forgot-password"
              onClick={(e) => {
                e.preventDefault();
                setForgotEmail("");
                setForgotMessage("");
                setDevResetToken("");
                setMessage("");
                setSharedStep("forgot");
              }}
            >
              Forgot Password?
            </a>
          </div>

          {message && <div className="auth-message">{message}</div>}

          <button type="submit" className="auth-button" disabled={submitting}>
            {submitting ? "Logging in..." : "Login"}
          </button>
        </form>
        )}

        <p className="auth-switch">
          Don't have an account? <Link to="/register">Register</Link>
        </p>
      </div>
    </div>
  );
}

export default Login;
