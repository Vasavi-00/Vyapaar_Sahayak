import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Save, ArrowRight } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function Settings() {
  const navigate = useNavigate();

  const [prefs, setPrefs] = useState({
    in_app_enabled: true,
    email_reminders_enabled: false,
    pending_doc_reminders: true,
    application_updates: true,
    service_updates: true,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [fbCategory, setFbCategory] = useState("general");
  const [fbRating, setFbRating] = useState(5);
  const [fbMessage, setFbMessage] = useState("");
  const [fbStatus, setFbStatus] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("notifications/preferences/")
      .then((res) => {
        if (!active) return;
        setPrefs({
          in_app_enabled: Boolean(res.data.in_app_enabled),
          email_reminders_enabled: Boolean(res.data.email_reminders_enabled),
          pending_doc_reminders: Boolean(res.data.pending_doc_reminders),
          application_updates: Boolean(res.data.application_updates),
          service_updates: Boolean(res.data.service_updates),
        });
      })
      .catch(() => {
        if (active) setError("Unable to load notification preferences.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const toggle = (key) => {
    setPrefs((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    try {
      await api.patch("notifications/preferences/", prefs);
      setMessage("Notification preferences saved.");
    } catch {
      setError("Could not save preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Settings" />

        <div className="dashboard-content">
          <section className="dashboard-section">
            <h2>Notification Preferences</h2>
            <p className="dashboard-message" style={{ marginBottom: 16 }}>
              Control which reminders and updates you receive. We never send
              fabricated deadlines or urgency spam.
            </p>

            {loading ? (
              <p className="dashboard-message">Loading preferences...</p>
            ) : (
              <form className="prefs-form" onSubmit={handleSave}>
                {[
                  ["in_app_enabled", "In-app notifications"],
                  ["pending_doc_reminders", "Pending document reminders"],
                  ["application_updates", "Application progress updates"],
                  ["service_updates", "Government service updates"],
                  [
                    "email_reminders_enabled",
                    "Email reminders (console/SMTP when configured)",
                  ],
                ].map(([key, label]) => (
                  <label className="pref-toggle-row" key={key}>
                    <input
                      type="checkbox"
                      checked={prefs[key]}
                      onChange={() => toggle(key)}
                    />
                    <span>{label}</span>
                  </label>
                ))}

                {message && <div className="success-message">{message}</div>}
                {error && <div className="error-message">{error}</div>}

                <div>
                  <button
                    type="submit"
                    className="voice-start-button link-btn"
                    style={{ border: 0, cursor: "pointer" }}
                    disabled={saving}
                  >
                    <Save size={15} /> {saving ? "Saving..." : "Save Preferences"}
                  </button>
                </div>
              </form>
            )}
          </section>

          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Business Profile &amp; Language</h2>
                <p>
                  Update your business details, sector classification, and
                  preferred language (English, Hindi, or Telugu).
                </p>
              </div>
              <button
                type="button"
                className="secondary-button"
                onClick={() => navigate("/business-profile")}
              >
                Open Business Profile <ArrowRight size={15} />
              </button>
            </div>
          </section>

          <section className="dashboard-section">
            <h2>Send Feedback</h2>
            <p className="dashboard-message" style={{ marginBottom: 14 }}>
              Share suggestions, voice accuracy feedback, or report outdated
              information.
            </p>
            <form
              className="prefs-form"
              onSubmit={async (e) => {
                e.preventDefault();
                setFbStatus("");
                try {
                  await api.post("admin-panel/feedback/", {
                    category: fbCategory,
                    rating: Number(fbRating),
                    message: fbMessage,
                  });
                  setFbMessage("");
                  setFbStatus("Thank you! Your feedback has been submitted.");
                } catch {
                  setFbStatus("Could not submit feedback. Please try again.");
                }
              }}
            >
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="fb-cat">Category</label>
                  <select
                    id="fb-cat"
                    value={fbCategory}
                    onChange={(e) => setFbCategory(e.target.value)}
                  >
                    <option value="general">General Feedback</option>
                    <option value="accuracy">Information Accuracy</option>
                    <option value="voice">Voice Assistant</option>
                    <option value="bug">Bug Report</option>
                  </select>
                </div>
                <div className="form-group">
                  <label htmlFor="fb-rating">Rating (1–5)</label>
                  <select
                    id="fb-rating"
                    value={fbRating}
                    onChange={(e) => setFbRating(e.target.value)}
                  >
                    <option value={5}>5 — Excellent</option>
                    <option value={4}>4 — Good</option>
                    <option value={3}>3 — Okay</option>
                    <option value={2}>2 — Needs Work</option>
                    <option value={1}>1 — Poor</option>
                  </select>
                </div>
              </div>
              <textarea
                rows={3}
                value={fbMessage}
                onChange={(e) => setFbMessage(e.target.value)}
                placeholder="Write your feedback here..."
                required
                style={{
                  padding: 10,
                  borderRadius: 8,
                  border: "1px solid #cbd5e1",
                  fontFamily: "inherit",
                }}
              />
              {fbStatus && <div className="success-message">{fbStatus}</div>}
              <div>
                <button
                  type="submit"
                  className="voice-start-button link-btn"
                  style={{ border: 0, cursor: "pointer" }}
                >
                  Submit Feedback
                </button>
              </div>
            </form>
          </section>
        </div>
      </main>
    </div>
  );
}

export default Settings;
