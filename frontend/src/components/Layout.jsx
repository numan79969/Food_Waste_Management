import NotificationPanel from "./NotificationPanel";

export default function Layout({ user, onLogout, children }) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Food Waste Management</p>
          <h1>Food Share Platform</h1>
        </div>
        <div className="topbar-actions">
          <div className="identity-pill">
            <strong>{user.full_name}</strong>
            <span>
              {user.role.role_name.toUpperCase()} | {user.status}
            </span>
          </div>
          <button className="btn danger" onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      {user.status !== "Active" && (
        <section className="status-banner">
          <p>
            Your account is currently <strong>{user.status}</strong>. Some workflow actions
            are restricted until admin verification.
          </p>
        </section>
      )}

      <main className="content-grid">
        <section className="dashboard-column">{children}</section>
        <NotificationPanel />
      </main>
    </div>
  );
}
