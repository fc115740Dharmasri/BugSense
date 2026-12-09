
import React from "react";
import { NavLink } from "react-router-dom";
import {
  Bug,
  LayoutDashboard,
  FolderKanban,
  FileText,
  CopyCheck,
  PlusCircle,
} from "lucide-react";

const menuItems = [
  { name: "Dashboard", path: "/", icon: LayoutDashboard, end: true, color: "purple" },
  { name: "Projects", path: "/projects", icon: FolderKanban, color: "blue" },
  { name: "New Bug Report", path: "/new-report", icon: PlusCircle, color: "green" },
  { name: "Bug Reports", path: "/reports", icon: FileText, color: "orange" },
  { name: "Duplicate Results", path: "/results", icon: CopyCheck, color: "pink" },
];

function Sidebar() {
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
              <span>{item.name}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div className="footer-logo">
          <Bug size={17} />
          <span>BugSense</span>
        </div>
        <p>Smart Bug Detection</p>
        <small>Version 1.0.0</small>
      </div>
    </aside>
  );
}

export default Sidebar;
