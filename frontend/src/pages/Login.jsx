
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bug, Lock, User } from "lucide-react";
import "../styles/Style.css";
import "../styles/NewPages.css";

function Login() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      setMessage("Please enter your username and password.");
      return;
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
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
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

        <p className="auth-switch">
          Don't have an account? <Link to="/register">Register</Link>
        </p>
      </div>
    </div>
  );
}

export default Login;
