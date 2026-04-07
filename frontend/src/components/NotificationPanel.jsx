import { useEffect, useMemo, useState } from "react";

import api, { extractApiError } from "../api/client";

export default function NotificationPanel() {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const unreadCount = useMemo(
    () => notifications.filter((item) => !item.is_read).length,
    [notifications]
  );

  const fetchNotifications = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/notifications/mine");
      setNotifications(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const markRead = async (id) => {
    try {
      await api.patch(`/notifications/${id}/read`);
      setNotifications((prev) =>
        prev.map((item) =>
          item.notification_id === id ? { ...item, is_read: true } : item
        )
      );
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  const markAllRead = async () => {
    try {
      await api.patch("/notifications/read-all");
      setNotifications((prev) => prev.map((item) => ({ ...item, is_read: true })));
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, []);

  return (
    <aside className="glass panel notifications-panel">
      <div className="panel-header">
        <h3>Notifications</h3>
        <span className="badge">{unreadCount} unread</span>
      </div>
      <div className="panel-actions">
        <button className="btn ghost" onClick={fetchNotifications} disabled={loading}>
          Refresh
        </button>
        <button className="btn ghost" onClick={markAllRead} disabled={!notifications.length}>
          Mark all
        </button>
      </div>
      {error && <p className="error-text">{error}</p>}
      <div className="notification-list">
        {loading && <p className="muted">Loading notifications...</p>}
        {!loading && !notifications.length && (
          <p className="muted">No notifications yet.</p>
        )}
        {notifications.map((item) => (
          <div
            key={item.notification_id}
            className={`notification-item ${item.is_read ? "read" : "unread"}`}
          >
            <strong>{item.title}</strong>
            <p>{item.message}</p>
            <div className="notification-meta">
              <small>{new Date(item.sent_at).toLocaleString()}</small>
              {!item.is_read && (
                <button
                  className="btn tiny"
                  onClick={() => markRead(item.notification_id)}
                >
                  Mark read
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}
