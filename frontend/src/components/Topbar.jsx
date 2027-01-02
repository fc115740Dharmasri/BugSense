import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Bell, ChevronDown, FolderKanban, Bug } from "lucide-react";
import {
  apiRequest,
  getCachedAccount,
  sanitizeAvatarUrl,
  sanitizeInternalPath,
} from "../api/client";

function Topbar() {
  const navigate = useNavigate();
  const searchInputRef = useRef(null);
  const searchWrapRef = useRef(null);
  const notifWrapRef = useRef(null);

  const [account, setAccount] = useState(getCachedAccount);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState({ projects: [], reports: [] });
  const [searchOpen, setSearchOpen] = useState(false);

  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);

  const loadNotifications = useCallback(async () => {
    try {
      const res = await apiRequest("/api/notifications");
      setNotifications(Array.isArray(res?.items) ? res.items : []);
      setUnreadCount(Number(res?.unreadCount) || 0);
    } catch {
      // Non-blocking chrome fetch
    }
  }, []);

  useEffect(() => {
    const syncAccount = () => {
      setAccount(getCachedAccount());
    };
    window.addEventListener("bugsenseAccountUpdated", syncAccount);
    window.addEventListener("storage", syncAccount);
    return () => {
      window.removeEventListener("bugsenseAccountUpdated", syncAccount);
      window.removeEventListener("storage", syncAccount);
    };
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadNotifications();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadNotifications]);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
      } else if (e.key === "Escape") {
        setSearchOpen(false);
        setNotifOpen(false);
      }
    };
    const handleClickOutside = (e) => {
      if (searchWrapRef.current && !searchWrapRef.current.contains(e.target)) {
        setSearchOpen(false);
      }
      if (notifWrapRef.current && !notifWrapRef.current.contains(e.target)) {
        setNotifOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  useEffect(() => {
    const q = searchQuery.trim();
    if (!q) {
      return;
    }
    let active = true;
    const timer = setTimeout(async () => {
      try {
        const res = await apiRequest("/api/search", { params: { q, limit: 8 } });
        if (active) {
          setSearchResults({
            projects: Array.isArray(res?.projects) ? res.projects : [],
            reports: Array.isArray(res?.reports) ? res.reports : [],
          });
          setSearchOpen(true);
        }
      } catch {
        if (active) {
          setSearchResults({ projects: [], reports: [] });
        }
      }
    }, 220);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [searchQuery]);

  const handleNotificationClick = async (item) => {
    setNotifOpen(false);
    if (!item.isRead) {
      try {
        await apiRequest(`/api/notifications/${item.id}/read`, {
          method: "PATCH",
        });
        setNotifications((prev) =>
          prev.map((n) => (n.id === item.id ? { ...n, isRead: true } : n))
        );
        setUnreadCount((prev) => Math.max(0, prev - 1));
      } catch {
        // Ignore read error
      }
    }
    const safeLink = sanitizeInternalPath(item.linkPath, "");
    if (safeLink) {
      navigate(safeLink);
    }
  };

  const isCollab = account?.accountType === "collaboration";
  const displayName = isCollab
    ? account?.teamName || "Collaboration Team"
    : account?.full_name || account?.name || "User";
  const displayRole = isCollab
    ? account?.teamTitle || "Collaboration Team"
    : account?.role || "Developer";
  const avatarPicture = sanitizeAvatarUrl(
    isCollab
      ? account?.teamPicture || ""
      : account?.profile_picture_url || account?.picture || ""
  );
  const avatarText = displayName.charAt(0).toUpperCase();

  const hasSearchHits =
    searchResults.projects.length > 0 || searchResults.reports.length > 0;

  return (
    <header className="topbar">
      <div
        className="topbar-search"
        ref={searchWrapRef}
        style={{ position: "relative" }}
      >
        <Search size={19} />
        <input
          ref={searchInputRef}
          type="text"
          placeholder="Search bug reports, projects..."
          value={searchQuery}
          onFocus={() => {
            if (searchQuery.trim()) setSearchOpen(true);
          }}
          onChange={(e) => {
            const val = e.target.value;
            setSearchQuery(val);
            if (!val.trim()) {
              setSearchOpen(false);
              setSearchResults({ projects: [], reports: [] });
            }
          }}
        />
        <span className="search-shortcut">Ctrl K</span>

        {searchOpen && searchQuery.trim() && (
          <div
            style={{
              position: "absolute",
              top: "calc(100% + 8px)",
              left: 0,
              right: 0,
              background: "#ffffff",
              border: "1px solid #e9edf3",
              borderRadius: 10,
              boxShadow: "0 10px 25px rgba(30,41,59,0.1)",
              zIndex: 40,
              maxHeight: 340,
              overflowY: "auto",
              padding: 8,
            }}
          >
            {!hasSearchHits ? (
              <div style={{ padding: "10px 12px", fontSize: 12, color: "#64748b" }}>
                No matching projects or bug reports.
              </div>
            ) : (
              <>
                {searchResults.projects.length > 0 && (
                  <div style={{ marginBottom: 6 }}>
                    <div
                      style={{
                        fontSize: 10,
                        fontWeight: 700,
                        color: "#94a3b8",
                        padding: "4px 10px",
                        textTransform: "uppercase",
                      }}
                    >
                      Projects
                    </div>
                    {searchResults.projects.map((p) => (
                      <button
                        key={`p-${p.project_id}`}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          setSearchQuery("");
                          navigate(`/reports?project=${encodeURIComponent(p.name)}`);
                        }}
                        style={{
                          width: "100%",
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                          padding: "8px 10px",
                          background: "transparent",
                          border: "none",
                          borderRadius: 6,
                          cursor: "pointer",
                          textAlign: "left",
                          color: "#334155",
                          fontSize: 12,
                        }}
                      >
                        <FolderKanban size={15} color="#4f46e5" />
                        <span style={{ flex: 1, fontWeight: 600 }}>{p.name}</span>
                        <span style={{ color: "#94a3b8", fontSize: 11 }}>{p.category}</span>
                      </button>
                    ))}
                  </div>
                )}

                {searchResults.reports.length > 0 && (
                  <div>
                    <div
                      style={{
                        fontSize: 10,
                        fontWeight: 700,
                        color: "#94a3b8",
                        padding: "4px 10px",
                        textTransform: "uppercase",
                      }}
                    >
                      Bug Reports
                    </div>
                    {searchResults.reports.map((r) => (
                      <button
                        key={`r-${r.bug_id}`}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false);
                          setSearchQuery("");
                          navigate(`/results?bugId=${r.bug_id}`);
                        }}
                        style={{
                          width: "100%",
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                          padding: "8px 10px",
                          background: "transparent",
                          border: "none",
                          borderRadius: 6,
                          cursor: "pointer",
                          textAlign: "left",
                          color: "#334155",
                          fontSize: 12,
                        }}
                      >
                        <Bug size={15} color="#f59e0b" />
                        <span
                          style={{
                            flex: 1,
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                        >
                          <strong>{r.report_id}</strong> — {r.summary}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>

      <div className="topbar-right">
        <div ref={notifWrapRef} style={{ position: "relative" }}>
          <button
            type="button"
            className="notification-button"
            aria-label="Notifications"
            style={{ cursor: "pointer" }}
            onClick={() => {
              const next = !notifOpen;
              setNotifOpen(next);
              if (next) loadNotifications();
            }}
          >
            <Bell size={20} />
            {unreadCount > 0 && <span className="notification-dot"></span>}
          </button>

          {notifOpen && (
            <div
              style={{
                position: "absolute",
                top: "calc(100% + 8px)",
                right: 0,
                width: 320,
                background: "#ffffff",
                border: "1px solid #e9edf3",
                borderRadius: 10,
                boxShadow: "0 10px 25px rgba(30,41,59,0.1)",
                zIndex: 40,
                maxHeight: 360,
                overflowY: "auto",
                padding: 10,
              }}
            >
              <div
                style={{
                  fontSize: 12,
                  fontWeight: 700,
                  color: "#1e293b",
                  padding: "4px 6px 8px",
                  borderBottom: "1px solid #edf0f5",
                  marginBottom: 6,
                }}
              >
                Notifications ({unreadCount} unread)
              </div>

              {notifications.length === 0 ? (
                <div style={{ padding: "12px 6px", fontSize: 12, color: "#64748b" }}>
                  No notifications yet.
                </div>
              ) : (
                notifications.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleNotificationClick(item)}
                    style={{
                      width: "100%",
                      textAlign: "left",
                      background: item.isRead ? "transparent" : "#f6f6ff",
                      border: "none",
                      borderRadius: 8,
                      padding: "8px 10px",
                      marginBottom: 4,
                      cursor: "pointer",
                      display: "block",
                    }}
                  >
                    <div style={{ fontSize: 12, fontWeight: 600, color: "#1e293b" }}>
                      {item.title}
                    </div>
                    <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>
                      {item.body}
                    </div>
                  </button>
                ))
              )}
            </div>
          )}
        </div>

        <div className="topbar-divider"></div>

        <button
          type="button"
          className="user-profile"
          onClick={() => navigate("/profile")}
          aria-label="Go to Profile"
          title="Profile"
        >
          <div className="user-avatar">
            {avatarPicture ? (
              <img
                src={avatarPicture}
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
