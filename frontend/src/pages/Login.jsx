import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bug, Lock, User, Mail, Eye, EyeOff } from "lucide-react";
import OtpVerificationStep, {
  generateDemoOtp,
} from "../components/OtpVerificationStep";
import "../styles/Style.css";
import "../styles/NewPages.css";

function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState("");

  // Frontend-only shared collaboration login OTP flow
  const [sharedStep, setSharedStep] = useState("credentials"); // "credentials" | "email" | "otp"
  const [pendingCollabAccount, setPendingCollabAccount] = useState(null);
  const [memberEmail, setMemberEmail] = useState("");
  const [generatedOtp, setGeneratedOtp] = useState("");
  const [otpInput, setOtpInput] = useState("");
  const [otpMessage, setOtpMessage] = useState("");

  const handleVerifyMemberEmail = (e) => {
    e.preventDefault();
    setOtpMessage("");
    const trimmedEmail = memberEmail.trim().toLowerCase();
    if (!trimmedEmail || !pendingCollabAccount) {
      setOtpMessage("Please enter your team member email address.");
      return;
    }

    const members = Array.isArray(pendingCollabAccount.members)
      ? pendingCollabAccount.members
      : [];
    const matchedMember = members.find(
      (m) => String(m.email || "").trim().toLowerCase() === trimmedEmail
    );

    if (!matchedMember) {
      setOtpMessage(
        "Unauthorized email. Only registered team members can access this shared account."
      );
      return;
    }

    if (matchedMember.emailVerified !== true) {
      setOtpMessage(
        "This email address is not verified yet. Ask the Team Leader to verify it on the Profile page."
      );
      return;
    }

    setGeneratedOtp(generateDemoOtp());
    setOtpInput("");
    setSharedStep("otp");
  };

  const handleVerifySharedOtp = (e) => {
    e.preventDefault();
    if (otpInput.trim() !== generatedOtp) {
      setOtpMessage("Invalid OTP. Please enter the correct 6-digit code.");
      return;
    }

    localStorage.setItem(
      "bugsenseAccount",
      JSON.stringify({
        ...pendingCollabAccount,
        isTeamLeader: false,
        activeMemberEmail: memberEmail.trim(),
      })
    );
    window.dispatchEvent(new Event("bugsenseAccountUpdated"));
    localStorage.setItem("bugsenseLoggedIn", "true");
    navigate("/dashboard", { replace: true });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmedUsername = username.trim();
    if (!trimmedUsername || !password) {
      setMessage("Please enter your username and password.");
      return;
    }

    try {
      const raw = localStorage.getItem("bugsenseAccount");
      if (raw) {
        const account = JSON.parse(raw);
        if (account?.accountType === "collaboration") {
          const isLeaderLogin =
            trimmedUsername === account.leaderUsername &&
            password === account.leaderPassword;
          const isSharedLogin =
            trimmedUsername === account.sharedUsername &&
            password === account.sharedPassword;

          if (isLeaderLogin) {
            localStorage.setItem(
              "bugsenseAccount",
              JSON.stringify({ ...account, isTeamLeader: true })
            );
            window.dispatchEvent(new Event("bugsenseAccountUpdated"));
            localStorage.setItem("bugsenseLoggedIn", "true");
            navigate("/dashboard", { replace: true });
            return;
          }

          if (isSharedLogin) {
            setPendingCollabAccount(account);
            setMemberEmail("");
            setOtpMessage("");
            setMessage("");
            setSharedStep("email");
            return;
          }

          if (
            trimmedUsername === account.leaderUsername ||
            trimmedUsername === account.sharedUsername
          ) {
            setMessage("Invalid password for this collaboration account.");
            return;
          }
        }
      }
    } catch {
      // Ignore storage read errors in frontend demo mode
    }

    localStorage.setItem("bugsenseLoggedIn", "true");
    navigate("/dashboard", { replace: true });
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

        {sharedStep === "email" ? (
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

            <button type="submit" className="auth-button">
              Send OTP
            </button>

            <button
              type="button"
              className="cancel-button"
              style={{ width: "100%", marginTop: 10 }}
              onClick={() => {
                setSharedStep("credentials");
                setOtpMessage("");
              }}
            >
              Back to Login
            </button>
          </form>
        ) : sharedStep === "otp" ? (
          <OtpVerificationStep
            email={memberEmail}
            demoOtp={generatedOtp}
            otpInput={otpInput}
            onOtpChange={(val) => {
              setOtpInput(val);
              setOtpMessage("");
            }}
            onVerify={handleVerifySharedOtp}
            onResend={() => {
              setGeneratedOtp(generateDemoOtp());
              setOtpInput("");
              setOtpMessage("A new 6-digit demo OTP has been generated.");
            }}
            onBack={() => {
              setSharedStep("email");
              setOtpMessage("");
            }}
            message={otpMessage}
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
                onChange={(e) => setUsername(e.target.value)}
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
                onChange={(e) => setPassword(e.target.value)}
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
            <a href="#forgot-password"
              onClick={(e) => {
                e.preventDefault();
                setMessage("Forgot Password functionality requires backend integration.");
              }}>
              Forgot Password?
            </a>
          </div>

          {message && <div className="auth-message">{message}</div>}

          <button type="submit" className="auth-button">
            Login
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
