import { useEffect, useState } from "react";
import { ShieldAlert, Save } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const TABS = [
  ["overview", "Overview"],
  ["users", "Users"],
  ["services", "Services"],
  ["rules", "Eligibility Rules"],
  ["audit", "Audit Logs"],
  ["feedback", "Feedback"],
];

function AdminDashboard() {
  const [tab, setTab] = useState("overview");
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [services, setServices] = useState([]);
  const [rules, setRules] = useState([]);
  const [logs, setLogs] = useState([]);
  const [feedback, setFeedback] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [forbidden, setForbidden] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("admin-panel/overview/"),
      api.get("admin-panel/users/"),
      api.get("admin-panel/services/"),
      api.get("admin-panel/rules/"),
      api.get("admin-panel/audit-logs/"),
      api.get("admin-panel/feedback/"),
    ])
      .then(([ov, u, s, r, l, f]) => {
        if (!active) return;
        setOverview(ov.data);
        setUsers(u.data || []);
        setServices(s.data || []);
        setRules(r.data || []);
        setLogs(l.data || []);
        setFeedback(f.data || []);
      })
      .catch((err) => {
        if (!active) return;
        if (err.response?.status === 403) {
          setForbidden(true);
        } else {
          setError("Unable to load admin dashboard data.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const refreshLogs = async () => {
    try {
      const res = await api.get("admin-panel/audit-logs/");
      setLogs(res.data || []);
    } catch {
      // ignore
    }
  };

  const updateUser = async (userId, payload) => {
    setError("");
    setMessage("");
    try {
      const res = await api.patch(`admin-panel/users/${userId}/`, payload);
      setUsers((prev) =>
        prev.map((u) => (u.id === userId ? { ...u, ...res.data } : u))
      );
      setMessage("User updated.");
      refreshLogs();
    } catch {
      setError("Failed to update user.");
    }
  };

  const updateService = async (serviceId, payload) => {
    setError("");
    setMessage("");
    try {
      const res = await api.patch(`admin-panel/services/${serviceId}/`, payload);
      setServices((prev) =>
        prev.map((s) => (s.id === serviceId ? { ...s, ...res.data } : s))
      );
      setMessage("Service updated and logged.");
      refreshLogs();
    } catch {
      setError("Failed to update service.");
    }
  };

  const updateRule = async (ruleId, payload) => {
    setError("");
    setMessage("");
    try {
      const res = await api.patch(`admin-panel/rules/${ruleId}/`, payload);
      setRules((prev) =>
        prev.map((r) => (r.id === ruleId ? { ...r, ...res.data } : r))
      );
      setMessage("Eligibility rule updated and logged.");
      refreshLogs();
    } catch {
      setError("Failed to update eligibility rule.");
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Admin Dashboard" />

        {loading ? (
          <p className="dashboard-message">Loading admin panel...</p>
        ) : forbidden ? (
          <div className="dashboard-section">
            <div className="dashboard-error">
              <ShieldAlert size={20} />
              <p>
                Access denied. Administrator permissions are required to view
                this dashboard.
              </p>
            </div>
          </div>
        ) : (
          <div className="dashboard-content">
            <div className="category-chips">
              {TABS.map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  className={tab === key ? "chip active" : "chip"}
                  onClick={() => setTab(key)}
                >
                  {label}
                </button>
              ))}
            </div>

            {message && <div className="success-message">{message}</div>}
            {error && <div className="error-message">{error}</div>}

            {tab === "overview" && overview && (
              <section className="dashboard-section">
                <h2>Platform Metrics</h2>
                <div className="eligi-stats-grid" style={{ marginTop: 14 }}>
                  {Object.entries(overview.metrics).map(([k, v]) => (
                    <div className="business-info-card" key={k}>
                      <span>{k.replace(/_/g, " ")}</span>
                      <h3>{v}</h3>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {tab === "users" && (
              <section className="dashboard-section">
                <h2>Registered Users</h2>
                <div className="admin-table-wrap">
                  <table className="admin-table">
                    <thead>
                      <tr>
                        <th>Email</th>
                        <th>Business</th>
                        <th>State</th>
                        <th>Role</th>
                        <th>Active</th>
                      </tr>
                    </thead>
                    <tbody>
                      {users.map((u) => (
                        <tr key={u.id}>
                          <td>{u.email}</td>
                          <td>{u.business_name || "—"}</td>
                          <td>{u.state || "—"}</td>
                          <td>
                            <select
                              value={u.role}
                              onChange={(e) =>
                                updateUser(u.id, { role: e.target.value })
                              }
                            >
                              <option value="business_owner">
                                Business Owner
                              </option>
                              <option value="admin">Admin</option>
                            </select>
                          </td>
                          <td>
                            <button
                              type="button"
                              className="secondary-button"
                              onClick={() =>
                                updateUser(u.id, { is_active: !u.is_active })
                              }
                            >
                              {u.is_active ? "Active" : "Disabled"}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {tab === "services" && (
              <section className="dashboard-section">
                <h2>Government Services Management</h2>
                <div className="doc-req-list">
                  {services.map((s) => (
                    <div className="doc-req-card" key={s.id}>
                      <div className="doc-req-top">
                        <h3>{s.name}</h3>
                        <select
                          value={s.availability_status}
                          onChange={(e) =>
                            updateService(s.id, {
                              availability_status: e.target.value,
                            })
                          }
                        >
                          <option value="available">Available</option>
                          <option value="coming_soon">Coming Soon</option>
                          <option value="disabled">Disabled</option>
                        </select>
                      </div>
                      <small className="doc-meta">
                        Portal: {s.official_portal_url} · Last verified:{" "}
                        {s.last_verified_date || "Not set"}
                      </small>
                      <button
                        type="button"
                        className="secondary-button"
                        style={{ width: "fit-content" }}
                        onClick={() =>
                          updateService(s.id, {
                            last_verified_date: new Date()
                              .toISOString()
                              .slice(0, 10),
                          })
                        }
                      >
                        <Save size={14} /> Mark Verified Today
                      </button>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {tab === "rules" && (
              <section className="dashboard-section">
                <h2>Eligibility Rules (Versioned)</h2>
                <div className="doc-req-list">
                  {rules.map((r) => (
                    <div className="doc-req-card" key={r.id}>
                      <div className="doc-req-top">
                        <h3>
                          {r.name} (v{r.version})
                        </h3>
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() =>
                            updateRule(r.id, { is_active: !r.is_active })
                          }
                        >
                          {r.is_active ? "Active" : "Inactive"}
                        </button>
                      </div>
                      <small className="doc-meta">
                        Service: {r.service_name} · Verified:{" "}
                        {r.last_verified_date}
                      </small>
                      <pre className="admin-json-box">
                        {JSON.stringify(r.parameters, null, 2)}
                      </pre>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {tab === "audit" && (
              <section className="dashboard-section">
                <h2>Administrative Audit Logs</h2>
                <div className="admin-table-wrap">
                  <table className="admin-table">
                    <thead>
                      <tr>
                        <th>Time</th>
                        <th>Actor</th>
                        <th>Action</th>
                        <th>Summary</th>
                      </tr>
                    </thead>
                    <tbody>
                      {logs.map((l) => (
                        <tr key={l.id}>
                          <td>{new Date(l.created_at).toLocaleString()}</td>
                          <td>{l.actor}</td>
                          <td>{l.action}</td>
                          <td>{l.summary}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {tab === "feedback" && (
              <section className="dashboard-section">
                <h2>User Feedback</h2>
                {feedback.length === 0 ? (
                  <p className="dashboard-message">No feedback submitted yet.</p>
                ) : (
                  <div className="doc-req-list">
                    {feedback.map((f) => (
                      <div className="doc-req-card" key={f.id}>
                        <div className="doc-req-top">
                          <strong>{f.user}</strong>
                          <span className="service-category-tag">
                            {f.category}
                            {f.rating ? ` · ${f.rating}/5` : ""}
                          </span>
                        </div>
                        <p>{f.message}</p>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default AdminDashboard;
