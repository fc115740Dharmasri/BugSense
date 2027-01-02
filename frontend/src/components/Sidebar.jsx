import { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Bug,
  LayoutDashboard,
  FolderKanban,
  Layers,
  FileText,
  CopyCheck,
  PlusCircle,
  UserCircle,
  LogOut,
} from "lucide-react";
import { apiRequest, clearSession, getCachedAccount } from "../api/client";

const menuItems = [
  {
    name: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    color: "purple",
  },
  {
    name: "Project Categories",
    path: "/project-categories",
    icon: Layers,
    color: "blue",
  },
  {
    name: "Projects",
    path: "/projects",
    icon: FolderKanban,
    color: "blue",
  },
  {
    name: "New Bug Report",
    path: "/new-report",
    icon: PlusCircle,
    color: "green",
  },
  {
    name: "Bug Reports",
    path: "/reports",
    icon: FileText,
    color: "orange",
  },
  {
    name: "Duplicate Results",
    path: "/results",
    icon: CopyCheck,
    color: "pink",
  },
  {
    name: "My Profile",
    path: "/profile",
    icon: UserCircle,
    color: "purple",
  },
];

function isCollaborationAccount() {
  const parsed = getCachedAccount();
  return parsed?.accountType === "collaboration";
}

function Sidebar() {
  const navigate = useNavigate();
  const [isCollab, setIsCollab] = useState(isCollaborationAccount);

  useEffect(() => {
    const syncAccount = () => {
      setIsCollab(isCollaborationAccount());
    };
    window.addEventListener("bugsenseAccountUpdated", syncAccount);
    window.addEventListener("storage", syncAccount);
    return () => {
      window.removeEventListener("bugsenseAccountUpdated", syncAccount);
      window.removeEventListener("storage", syncAccount);
    };
  }, []);

  const handleLogout = async () => {
    try {
      await apiRequest("/api/auth/logout", {
        method: "POST",
        skipAuthClear: true,
      });
    } catch {
      // Clear local session even if server token already expired
    } finally {
      clearSession();
      navigate("/login", { replace: true });
    }
  };

  return (
    <aside className="sidebar">

      <div className="sidebar-logo">
        <div className="logo-icon">
          <Bug size={23} />
        </div>
        <div>
          <h2>BugSense</h2>
          <span>Bug Detection System</span>
        </div>
      </div>

      <div className="sidebar-section-title">MENU</div>

      <nav className="sidebar-menu">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.end}
              className={({ isActive }) =>
                isActive ? "menu-item active" : "menu-item"
              }
            >
              <Icon
                size={19}
                className={`menu-icon ${item.color}`}
              />
              <span>
                {item.path === "/profile" && isCollab ? "Profiles" : item.name}
              </span>
            </NavLink>
          );
        })}
      </nav>

      {/* Logout Button */}
      <button className="logout-button" onClick={handleLogout}>
        <LogOut size={19} />
        <span>Logout</span>
      </button>

      <div className="sidebar-footer">
        <div className="footer-logo">
          <Bug size={17} />
          <span>BugSense</span>
        </div>
        <p>Smart Bug Detection</p>
        <small>Version 1.1.0</small>
      </div>

    </aside>
  );
}

export default Sidebar;
