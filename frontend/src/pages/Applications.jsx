import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CheckSquare,
  ExternalLink,
  FileCheck2,
  Plus,
  Save,
  ShieldCheck,
  Square,
  Trash2,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const STATUS_OPTIONS = [
  ["not_started", "Not Started"],
  ["information_required", "Information Required"],
  ["eligibility_review", "Eligibility Review"],
  ["documents_pending", "Documents Pending"],
  ["ready_for_submission", "Ready for Submission"],
  ["submitted_externally", "Submitted Externally"],
  ["awaiting_response", "Awaiting Response"],
  ["approved", "Approved"],
  ["rejected", "Rejected"],
  ["closed", "Closed"],
];

function Applications() {
  const navigate = useNavigate();

  const [services, setServices] = useState([]);
  const [applications, setApplications] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [serviceToStart, setServiceToStart] = useState("");
  const [disclaimer, setDisclaimer] = useState("");
  const [editDraft, setEditDraft] = useState({
    status: "not_started",
    notes: "",
    external_reference: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("services/?status=available"),
      api.get("applications/"),
    ])
      .then(([svcRes, appRes]) => {
        if (!active) return;
        const svcItems = Array.isArray(svcRes.data)
          ? svcRes.data
          : svcRes.data.results || [];
        setServices(svcItems);
        setServiceToStart(svcItems[0]?.slug || "");

        const appItems = appRes.data.results || [];
        setApplications(appItems);
        setDisclaimer(appRes.data.disclaimer || "");
        if (appItems.length > 0) {
          setSelectedId(appItems[0].id);
          setEditDraft({
            status: appItems[0].status,
            notes: appItems[0].notes || "",
            external_reference: appItems[0].external_reference || "",
          });
        }
      })
      .catch(() => {
        if (active) setError("Unable to load applications.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const activeApp =
    applications.find((a) => a.id === selectedId) || applications[0] || null;

  const selectApplication = (app) => {
    setSelectedId(app.id);
    setEditDraft({
      status: app.status,
      notes: app.notes || "",
      external_reference: app.external_reference || "",
    });
    setMessage("");
    setError("");
  };

  const upsertApp = (updated) => {
    setApplications((prev) => {
      const exists = prev.some((a) => a.id === updated.id);
      if (exists) return prev.map((a) => (a.id === updated.id ? updated : a));
      return [updated, ...prev];
    });
    selectApplication(updated);
  };

  const handleStartWorkflow = async () => {
    if (!serviceToStart) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const res = await api.post("applications/", {
        service_slug: serviceToStart,
      });
      upsertApp(res.data);
      setMessage(
        `Preparation workflow ready for ${res.data.service_name}. Linked document checklist created.`
      );
    } catch (err) {
      setError(
        err.response?.data?.error || "Could not start preparation workflow."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleSaveDetails = async (e) => {
    e.preventDefault();
    if (!activeApp) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const res = await api.patch(`applications/${activeApp.id}/`, {
        status: editDraft.status,
        notes: editDraft.notes,
        external_reference: editDraft.external_reference.trim(),
      });
      upsertApp(res.data);
      setMessage("Application progress saved.");
    } catch (err) {
      setError(
        err.response?.data?.error || "Could not update application progress."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleToggleStep = async (stepNumber) => {
    if (!activeApp) return;
    const current = Array.isArray(activeApp.completed_steps)
      ? activeApp.completed_steps
      : [];
    const nextSteps = current.includes(stepNumber)
      ? current.filter((n) => n !== stepNumber)
      : [...current, stepNumber];

    setError("");
    try {
      const res = await api.patch(`applications/${activeApp.id}/`, {
        completed_steps: nextSteps,
      });
      upsertApp(res.data);
    } catch {
      setError("Could not update step completion.");
    }
  };

  const handleDelete = async (id) => {
    setError("");
    try {
      await api.delete(`applications/${id}/`);
      const remaining = applications.filter((a) => a.id !== id);
      setApplications(remaining);
      if (remaining.length > 0) {
        selectApplication(remaining[0]);
      } else {
        setSelectedId(null);
      }
      setMessage("Application workflow deleted.");
    } catch {
      setError("Could not delete workflow.");
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="My Applications" />

        <div className="dashboard-content">
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Application Preparation Workflows</h2>
                <p>
                  Track readiness steps, document checklists, notes, and
                  external portal reference numbers in one place.
                </p>
              </div>
            </div>

            <div className="checklist-gen-bar">
              <select
                value={serviceToStart}
                onChange={(e) => setServiceToStart(e.target.value)}
                aria-label="Choose a service to start"
              >
                {services.map((svc) => (
                  <option key={svc.slug} value={svc.slug}>
                    {svc.name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                className="voice-start-button link-btn"
                style={{ border: 0, cursor: "pointer" }}
                onClick={handleStartWorkflow}
                disabled={saving || !serviceToStart}
              >
                <Plus size={16} /> Start Preparation Workflow
              </button>
            </div>

            {message && (
              <div className="success-message" style={{ marginTop: 12 }}>
                {message}
              </div>
            )}
            {error && (
              <div className="error-message" style={{ marginTop: 12 }}>
                {error}
              </div>
            )}
          </section>

          {loading ? (
            <p className="dashboard-message">Loading applications...</p>
          ) : !activeApp ? (
            <div className="empty-state">
              <h2>No applications started yet</h2>
              <p>
                Select a government service above to create your preparation
                workflow and linked document checklist.
              </p>
            </div>
          ) : (
            <div className="checklist-page-grid">
              <aside className="assistant-history-panel">
                <div className="assistant-history-header">
                  <h3>Your Workflows</h3>
                </div>
                <div className="assistant-history-list">
                  {applications.map((app) => (
                    <div
                      key={app.id}
                      className={`history-item ${
                        activeApp.id === app.id ? "active" : ""
                      }`}
                      onClick={() => selectApplication(app)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") selectApplication(app);
                      }}
                    >
                      <div className="history-item-text">
                        <strong>{app.service_name}</strong>
                        <span>
                          {app.status_label} · {app.progress.percentage}% steps
                        </span>
                      </div>
                      <button
                        type="button"
                        className="history-delete-btn"
                        aria-label="Delete workflow"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(app.id);
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  ))}
                </div>
              </aside>

              <section className="dashboard-section">
                <div className="section-heading">
                  <div>
                    <h2>{activeApp.service_name}</h2>
                    <p>
                      Steps: {activeApp.progress.completed_steps_count}/
                      {activeApp.progress.total_steps_count} (
                      {activeApp.progress.percentage}%)
                      {activeApp.checklist_summary
                        ? ` · Checklist: ${activeApp.checklist_summary.completed_count}/${activeApp.checklist_summary.total_count} (${activeApp.checklist_summary.completion_percentage}%)`
                        : ""}
                    </p>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() =>
                        navigate(`/documents?service=${activeApp.service_slug}`)
                      }
                    >
                      <FileCheck2 size={15} /> Open Checklist
                    </button>
                    <a
                      href={activeApp.official_portal_url}
                      target="_blank"
                      rel="noreferrer"
                      className="secondary-button"
                      style={{ textDecoration: "none" }}
                    >
                      Official Portal <ExternalLink size={14} />
                    </a>
                  </div>
                </div>

                {activeApp.eligibility_status && (
                  <div className="dashboard-notice" style={{ marginBottom: 16 }}>
                    <ShieldCheck size={18} />
                    <p>
                      <strong>Last Eligibility Check:</strong>{" "}
                      {activeApp.eligibility_status.label}
                      {activeApp.eligibility_status.classification
                        ? ` (${activeApp.eligibility_status.classification})`
                        : ""}{" "}
                      —{" "}
                      <button
                        type="button"
                        className="service-link"
                        style={{ display: "inline", padding: 0 }}
                        onClick={() => navigate("/eligibility")}
                      >
                        View details <ArrowRight size={13} />
                      </button>
                    </p>
                  </div>
                )}

                <form className="app-detail-form" onSubmit={handleSaveDetails}>
                  <div className="form-row">
                    <div className="form-group">
                      <label htmlFor="app-status">Workflow Status</label>
                      <select
                        id="app-status"
                        value={editDraft.status}
                        onChange={(e) =>
                          setEditDraft((prev) => ({
                            ...prev,
                            status: e.target.value,
                          }))
                        }
                      >
                        {STATUS_OPTIONS.map(([val, label]) => (
                          <option key={val} value={val}>
                            {label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="form-group">
                      <label htmlFor="app-ext-ref">
                        External Reference Number (optional, manual entry)
                      </label>
                      <input
                        id="app-ext-ref"
                        type="text"
                        placeholder="e.g., ARN or portal reference after filing"
                        value={editDraft.external_reference}
                        onChange={(e) =>
                          setEditDraft((prev) => ({
                            ...prev,
                            external_reference: e.target.value,
                          }))
                        }
                      />
                    </div>
                  </div>

                  <div className="form-group">
                    <label htmlFor="app-notes">Preparation Notes</label>
                    <textarea
                      id="app-notes"
                      rows={3}
                      placeholder="Track queries, office visits, or follow-ups (never enter Aadhaar/OTPs)..."
                      value={editDraft.notes}
                      onChange={(e) =>
                        setEditDraft((prev) => ({
                          ...prev,
                          notes: e.target.value,
                        }))
                      }
                    />
                  </div>

                  <div>
                    <button
                      type="submit"
                      className="voice-start-button link-btn"
                      style={{ border: 0, cursor: "pointer" }}
                      disabled={saving}
                    >
                      <Save size={15} /> {saving ? "Saving..." : "Save Progress"}
                    </button>
                  </div>
                </form>

                {activeApp.step_by_step_guide?.length > 0 && (
                  <div style={{ marginTop: 22 }}>
                    <h3 className="profile-section-title">
                      Official Process Steps
                    </h3>
                    <div className="steps-grid">
                      {activeApp.step_by_step_guide.map((step) => {
                        const checked = (
                          activeApp.completed_steps || []
                        ).includes(step.step);
                        return (
                          <div
                            key={step.step}
                            className={`step-card clickable ${
                              checked ? "completed-item" : ""
                            }`}
                            onClick={() => handleToggleStep(step.step)}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") handleToggleStep(step.step);
                            }}
                          >
                            {checked ? (
                              <CheckSquare
                                size={22}
                                color="#16a34a"
                                style={{ flexShrink: 0 }}
                              />
                            ) : (
                              <Square
                                size={22}
                                color="#64748b"
                                style={{ flexShrink: 0 }}
                              />
                            )}
                            <div>
                              <h3 className={checked ? "item-done-text" : ""}>
                                Step {step.step}: {step.title}
                              </h3>
                              <p>{step.description}</p>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </section>
            </div>
          )}

          <div className="dashboard-notice">
            <ShieldCheck size={20} />
            <p>
              {disclaimer ||
                "Vyapaar Sahayak tracks your preparation progress only. Actual submissions must be completed directly on the official government portal."}
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Applications;
