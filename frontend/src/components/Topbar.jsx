import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Bell, ChevronDown } from "lucide-react";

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

function Topbar() {
  const navigate = useNavigate();
  const [collabAccount, setCollabAccount] = useState(readCollaborationAccount);

  useEffect(() => {
    const syncAccount = () => {
      setCollabAccount(readCollaborationAccount());
    };
    window.addEventListener("bugsenseAccountUpdated", syncAccount);
    window.addEventListener("storage", syncAccount);
    return () => {
      window.removeEventListener("bugsenseAccountUpdated", syncAccount);
      window.removeEventListener("storage", syncAccount);
    };
  }, []);

  const displayName = collabAccount?.teamName || "User";
  const displayRole = collabAccount
    ? collabAccount.teamTitle || "Collaboration Team"
    : "Developer";
  const avatarText = displayName.charAt(0).toUpperCase();
  const teamPicture = collabAccount?.teamPicture || "";

  return (
    <header className="topbar">
      <div className="topbar-search">
        <Search size={19} />
        <input
          type="text"
          placeholder="Search bug reports, projects..."
        />
        <span className="search-shortcut">Ctrl K</span>
      </div>

      <div className="topbar-right">
        <button className="notification-button" aria-label="Notifications">
          <Bell size={20} />
          <span className="notification-dot"></span>
        </button>

        <div className="topbar-divider"></div>

        <button
          type="button"
          className="user-profile"
          onClick={() => navigate("/profile")}
          aria-label="Go to Profile"
          title="Profile"
        >
          <div className="user-avatar">
            {teamPicture ? (
              <img
                src={teamPicture}
                alt={displayName}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  borderRadius: "50%",
                }}
              />
            ) : (
              avatarText
            )}
          </div>
          <div className="user-details">
            <strong>{displayName}</strong>
            <span>{displayRole}</span>
          </div>
          <ChevronDown size={17} />
        </button>
      </div>
    </header>
  );
}

export default Topbar;
