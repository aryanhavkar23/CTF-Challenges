import React from "react";
import { NavLink, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { label: "Dashboard", path: "/", locked: false },
  { label: "Customers", path: "/customers", locked: false },
  { label: "Leads", path: "/leads", locked: false },
  { label: "Sales Pipeline", path: "/pipeline", locked: true, stage: "Upcoming" },
  { label: "Email Templates", path: "/templates", locked: false },
  { label: "Reports", path: "/reports", locked: false },
  { label: "Employee Directory", path: "/directory", locked: false },
  { label: "Challenge Center", path: "/challenges", locked: false },
  { label: "Settings", path: "/settings", locked: false },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";

  const visibleNavItems = NAV_ITEMS.filter((item) => {
    if (!isParticipant) return true;
    return !["/", "/pipeline", "/settings"].includes(item.path);
  }).map((item) => {
    if (isParticipant && item.path === "/challenges") {
      return { ...item, label: "Investigation Notes" };
    }
    return item;
  });

  const currentNav = visibleNavItems.find((item) => item.path === location.pathname);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-title">
            <span className="brand-dot" />
            CRM
          </div>
          <div className="brand-subtitle">Enterprise Revenue Suite</div>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">CRM Workspace</div>
          {visibleNavItems.filter((i) => !["/challenges", "/settings"].includes(i.path)).map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""} ${item.locked ? "locked" : ""}`
              }
            >
              <span>{item.label}</span>
              {item.locked && <span className="nav-badge">{item.stage}</span>}
            </NavLink>
          ))}

          <div className="nav-section-label">{isParticipant ? "Workspace" : "Security Lab"}</div>
          {visibleNavItems.filter((i) => ["/challenges", "/settings"].includes(i.path)).map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          {isParticipant ? (
            <>
              <div>Enterprise Edition</div>
              <div style={{ marginTop: "4px", color: "#64748b" }}>Customer &amp; Revenue Suite</div>
            </>
          ) : (
            <>
              <div>All 5 Stages Active</div>
              <div style={{ marginTop: "4px", color: "#64748b" }}>Local Educational CTF</div>
            </>
          )}
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">{currentNav ? currentNav.label : "CRM"}</div>
          <div className="topbar-user">
            <div className="user-meta">
              <div className="user-name">{user?.full_name}</div>
              <div className="user-role">{user?.role?.name}</div>
            </div>
            <button type="button" className="btn btn-secondary" onClick={logout}>
              Sign Out
            </button>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
