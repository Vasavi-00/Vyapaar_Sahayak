import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, CheckCheck, ArrowRight } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function Notifications() {
  const navigate = useNavigate();

  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [filterUnread, setFilterUnread] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get(`notifications/${filterUnread ? "?unread=true" : ""}`)
      .then((res) => {
        if (!active) return;
        setNotifications(res.data.results || []);
        setUnreadCount(res.data.unread_count || 0);
        setError("");
      })
      .catch(() => {
        if (active) setError("Unable to load notifications.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [filterUnread]);

  const markRead = async (id) => {
    try {
      await api.post(`notifications/${id}/read/`);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      setError("Could not mark notification as read.");
    }
  };

  const markAllRead = async () => {
    try {
      await api.post("notifications/mark-all-read/");
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      setError("Could not mark all notifications as read.");
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Notifications" />

        <div className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Reminders &amp; Updates</h2>
              <p>{unreadCount} unread notification(s)</p>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <button
                type="button"
                className={filterUnread ? "chip active" : "chip"}
                onClick={() => setFilterUnread((v) => !v)}
              >
                {filterUnread ? "Showing Unread" : "Unread Only"}
              </button>
              <button
                type="button"
                className="secondary-button"
                onClick={markAllRead}
                disabled={unreadCount === 0}
              >
                <CheckCheck size={15} /> Mark All Read
              </button>
            </div>
          </div>

          {error && <div className="error-message">{error}</div>}

          {loading ? (
            <p className="dashboard-message">Loading notifications...</p>
          ) : notifications.length === 0 ? (
            <div className="empty-state">
              <Bell size={32} style={{ color: "#2563eb", marginBottom: 8 }} />
              <h3>You&apos;re all caught up</h3>
              <p>
                Progress reminders and workflow updates will appear here as you
                use Vyapaar Sahayak.
              </p>
            </div>
          ) : (
            <div className="notif-list">
              {notifications.map((notif) => (
                <div
                  key={notif.id}
                  className={`notif-card ${notif.is_read ? "read" : "unread"}`}
                >
                  <div>
                    <div className="notif-top">
                      <strong>{notif.title}</strong>
                      <span className="service-category-tag">
                        {notif.category}
                      </span>
                    </div>
                    <p>{notif.message}</p>
                    <small className="doc-meta">
                      {new Date(notif.created_at).toLocaleString()}
                    </small>
                  </div>

                  <div className="notif-actions">
                    {notif.link && (
                      <button
                        type="button"
                        className="service-link"
                        onClick={() => navigate(notif.link)}
                      >
                        Open <ArrowRight size={14} />
                      </button>
                    )}
                    {!notif.is_read && (
                      <button
                        type="button"
                        className="secondary-button"
                        onClick={() => markRead(notif.id)}
                      >
                        Mark Read
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default Notifications;
