import React from "react";
import { Search, Bell, ChevronDown } from "lucide-react";

function Topbar() {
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

        <div className="user-profile">
          <div className="user-avatar">U</div>
          <div className="user-details">
            <strong>User</strong>
            <span>Developer</span>
          </div>
          <ChevronDown size={17} />
        </div>
      </div>
    </header>
  );
}

export default Topbar;