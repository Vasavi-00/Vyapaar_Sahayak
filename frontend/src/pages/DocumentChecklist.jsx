import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  CheckSquare,
  Download,
  ExternalLink,
  FileDown,
  Plus,
  ShieldAlert,
  Square,
  Trash2,
  Upload,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function DocumentChecklist() {
  const [searchParams] = useSearchParams();
  const initialServiceSlug = searchParams.get("service") || "";

  const [services, setServices] = useState([]);
  const [checklists, setChecklists] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [serviceToGenerate, setServiceToGenerate] = useState(initialServiceSlug);
  const [filterMode, setFilterMode] = useState("all");
  const [noteDrafts, setNoteDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("services/?status=available"),
      api.get("documents/checklists/"),
    ])
      .then(([svcRes, clRes]) => {
        if (!active) return;
        const svcItems = Array.isArray(svcRes.data)
          ? svcRes.data
          : svcRes.data.results || [];
        setServices(svcItems);
        setServiceToGenerate((prev) => prev || svcItems[0]?.slug || "");

        const clItems = Array.isArray(clRes.data) ? clRes.data : [];
        setChecklists(clItems);
        if (clItems.length > 0) {
          const matched = initialServiceSlug
            ? clItems.find((c) => c.service_slug === initialServiceSlug)
            : null;
          setSelectedId(matched ? matched.id : clItems[0].id);
        }
      })
      .catch(() => {
        if (active) setError("Unable to load document checklists.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [initialServiceSlug]);

  const activeChecklist =
    checklists.find((c) => c.id === selectedId) || checklists[0] || null;

  const replaceChecklist = (updated) => {
    setChecklists((prev) => {
      const exists = prev.some((c) => c.id === updated.id);
      if (exists) return prev.map((c) => (c.id === updated.id ? updated : c));
      return [updated, ...prev];
    });
    setSelectedId(updated.id);
  };

  const refreshChecklist = async (id) => {
    const res = await api.get(`documents/checklists/${id}/`);
    replaceChecklist(res.data);
  };

  const handleGenerate = async () => {
    if (!serviceToGenerate) return;
    setBusyAction("generate");
    setError("");
    setMessage("");
    try {
      const res = await api.post("documents/checklists/generate/", {
        service_slug: serviceToGenerate,
      });
      replaceChecklist(res.data);
      setMessage(`Checklist ready for ${res.data.service_name}.`);
    } catch (err) {
      setError(
        err.response?.data?.error || "Could not generate document checklist."
      );
    } finally {
      setBusyAction("");
    }
  };

  const handleToggleItem = async (item) => {
    setError("");
    try {
      await api.patch(`documents/items/${item.id}/`, {
        is_completed: !item.is_completed,
      });
      await refreshChecklist(activeChecklist.id);
    } catch {
      setError("Could not update item status.");
    }
  };

  const handleSaveNote = async (item) => {
    setError("");
    setMessage("");
    const noteText =
      noteDrafts[item.id] !== undefined ? noteDrafts[item.id] : item.notes || "";
    try {
      await api.patch(`documents/items/${item.id}/`, { notes: noteText });
      await refreshChecklist(activeChecklist.id);
      setMessage("Note saved.");
    } catch {
      setError("Could not save note.");
    }
  };

  const handleFileUpload = async (item, file) => {
    if (!file) return;
    setBusyAction(`upload-${item.id}`);
    setError("");
    setMessage("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      await api.post(`documents/items/${item.id}/upload/`, formData);
      await refreshChecklist(activeChecklist.id);
      setMessage(`Uploaded supporting file for "${item.name}".`);
    } catch (err) {
      setError(
        err.response?.data?.error || "Could not upload supporting document."
      );
    } finally {
      setBusyAction("");
    }
  };

  const handleFileRemove = async (item) => {
    setError("");
    try {
      await api.delete(`documents/items/${item.id}/upload/`);
      await refreshChecklist(activeChecklist.id);
      setMessage("Supporting file removed.");
    } catch {
      setError("Could not remove supporting file.");
    }
  };

  const handleFileDownload = async (item) => {
    try {
      const res = await api.get(`documents/items/${item.id}/download/`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(res.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = item.original_filename || "document";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setError("Unable to download file.");
    }
  };

  const handleDownloadPdf = async () => {
    if (!activeChecklist) return;
    setBusyAction("pdf");
    setError("");
    try {
      const res = await api.get(
        `documents/checklists/${activeChecklist.id}/pdf/`,
        { responseType: "blob" }
      );
      const url = window.URL.createObjectURL(
        new Blob([res.data], { type: "application/pdf" })
      );
      const link = document.createElement("a");
      link.href = url;
      link.download = `${activeChecklist.service_slug}-checklist.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setError("Could not download PDF checklist.");
    } finally {
      setBusyAction("");
    }
  };

  const handleDeleteChecklist = async (id) => {
    setError("");
    try {
      await api.delete(`documents/checklists/${id}/`);
      const remaining = checklists.filter((c) => c.id !== id);
      setChecklists(remaining);
      setSelectedId(remaining[0]?.id || null);
      setMessage("Checklist deleted.");
    } catch {
      setError("Could not delete checklist.");
    }
  };

  const filteredItems = (activeChecklist?.items || []).filter((item) => {
    if (filterMode === "pending") return !item.is_completed;
    if (filterMode === "completed") return item.is_completed;
    if (filterMode === "mandatory") return item.requirement_type === "mandatory";
    if (filterMode === "conditional")
      return item.requirement_type === "conditional";
    return true;
  });

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Document Checklist" />

        <div className="dashboard-content">
          {/* Generator bar */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Personalized Document Checklist Generator</h2>
                <p>
                  Generate checklists per service, track readiness, and export as
                  PDF. Sensitive IDs are blocked from upload for your safety.
                </p>
              </div>
            </div>

            <div className="checklist-gen-bar">
              <select
                value={serviceToGenerate}
                onChange={(e) => setServiceToGenerate(e.target.value)}
                aria-label="Select government service"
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
                onClick={handleGenerate}
                disabled={busyAction === "generate" || !serviceToGenerate}
              >
                <Plus size={16} />{" "}
                {busyAction === "generate"
                  ? "Generating..."
                  : "Generate / Refresh Checklist"}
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
            <p className="dashboard-message">Loading checklists...</p>
          ) : !activeChecklist ? (
            <div className="empty-state">
              <h3>No checklists generated yet</h3>
              <p>
                Choose a government service above and click{" "}
                <strong>Generate / Refresh Checklist</strong> to begin.
              </p>
            </div>
          ) : (
            <div className="checklist-page-grid">
              {/* Saved checklist selector */}
              <aside className="assistant-history-panel">
                <div className="assistant-history-header">
                  <h3>Your Checklists</h3>
                </div>
                <div className="assistant-history-list">
                  {checklists.map((cl) => (
                    <div
                      key={cl.id}
                      className={`history-item ${
                        activeChecklist.id === cl.id ? "active" : ""
                      }`}
                      onClick={() => setSelectedId(cl.id)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") setSelectedId(cl.id);
                      }}
                    >
                      <div className="history-item-text">
                        <strong>{cl.service_name}</strong>
                        <span>
                          {cl.summary.completed_count}/{cl.summary.total_count}{" "}
                          done ({cl.summary.completion_percentage}%)
                        </span>
                      </div>
                      <button
                        type="button"
                        className="history-delete-btn"
                        aria-label="Delete checklist"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteChecklist(cl.id);
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  ))}
                </div>
              </aside>

              {/* Active checklist details */}
              <section className="dashboard-section">
                <div className="section-heading">
                  <div>
                    <h2>{activeChecklist.service_name}</h2>
                    <p>
                      {activeChecklist.summary.completed_count} of{" "}
                      {activeChecklist.summary.total_count} completed (
                      {activeChecklist.summary.completion_percentage}%)
                    </p>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={handleDownloadPdf}
                      disabled={busyAction === "pdf"}
                    >
                      <FileDown size={15} />{" "}
                      {busyAction === "pdf" ? "Preparing..." : "Download PDF"}
                    </button>
                    <a
                      href={activeChecklist.official_portal_url}
                      target="_blank"
                      rel="noreferrer"
                      className="secondary-button"
                      style={{ textDecoration: "none" }}
                    >
                      Official Portal <ExternalLink size={14} />
                    </a>
                  </div>
                </div>

                <div className="progress-track" style={{ marginBottom: 16 }}>
                  <div
                    className="progress-fill"
                    style={{
                      width: `${activeChecklist.summary.completion_percentage}%`,
                    }}
                  />
                </div>

                <div className="category-chips">
                  {[
                    ["all", "All"],
                    ["pending", "Pending"],
                    ["completed", "Completed"],
                    ["mandatory", "Mandatory"],
                    ["conditional", "Conditional"],
                  ].map(([val, label]) => (
                    <button
                      key={val}
                      type="button"
                      className={filterMode === val ? "chip active" : "chip"}
                      onClick={() => setFilterMode(val)}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                <div className="doc-req-list">
                  {filteredItems.map((item) => (
                    <div
                      key={item.id}
                      className={`doc-req-card ${
                        item.is_completed ? "completed-item" : ""
                      }`}
                    >
                      <div className="doc-req-top">
                        <button
                          type="button"
                          className="checklist-toggle-btn"
                          onClick={() => handleToggleItem(item)}
                        >
                          {item.is_completed ? (
                            <CheckSquare size={20} color="#16a34a" />
                          ) : (
                            <Square size={20} color="#64748b" />
                          )}
                          <span
                            className={item.is_completed ? "item-done-text" : ""}
                          >
                            {item.name}
                          </span>
                        </button>

                        <div className="doc-req-badges">
                          <span
                            className={
                              item.requirement_type === "mandatory"
                                ? "req-badge mandatory"
                                : "req-badge conditional"
                            }
                          >
                            {item.requirement_type === "mandatory"
                              ? "Mandatory"
                              : "Conditional"}
                          </span>
                          {item.is_sensitive && (
                            <span className="req-badge sensitive">
                              <ShieldAlert size={12} /> Official Portal Only
                            </span>
                          )}
                        </div>
                      </div>

                      <p>{item.reason}</p>
                      {item.condition_description && (
                        <small className="doc-meta">
                          <strong>When required:</strong>{" "}
                          {item.condition_description}
                        </small>
                      )}
                      {item.accepted_formats && (
                        <small className="doc-meta">
                          <strong>Format:</strong> {item.accepted_formats}
                        </small>
                      )}

                      {item.is_sensitive ? (
                        <div className="sensitive-upload-notice">
                          <ShieldAlert size={15} />
                          <span>
                            Uploads disabled for privacy — submit this document
                            only on the official government portal.
                          </span>
                        </div>
                      ) : (
                        <div className="checklist-upload-row">
                          {item.has_file ? (
                            <>
                              <span className="uploaded-file-name">
                                Attached: {item.original_filename}
                              </span>
                              <button
                                type="button"
                                className="secondary-button"
                                onClick={() => handleFileDownload(item)}
                              >
                                <Download size={14} /> Download
                              </button>
                              <button
                                type="button"
                                className="history-delete-btn"
                                onClick={() => handleFileRemove(item)}
                                title="Remove file"
                              >
                                <Trash2 size={15} />
                              </button>
                            </>
                          ) : (
                            <label className="upload-file-label">
                              <Upload size={14} />
                              <span>
                                {busyAction === `upload-${item.id}`
                                  ? "Uploading..."
                                  : "Upload Supporting File (PDF/JPG/PNG, max 5 MB)"}
                              </span>
                              <input
                                type="file"
                                accept=".pdf,.jpg,.jpeg,.png"
                                hidden
                                onChange={(e) => {
                                  const file = e.target.files?.[0];
                                  e.target.value = "";
                                  handleFileUpload(item, file);
                                }}
                              />
                            </label>
                          )}
                        </div>
                      )}

                      <div className="checklist-note-row">
                        <input
                          type="text"
                          placeholder="Add a personal note (never enter IDs/OTPs)..."
                          value={
                            noteDrafts[item.id] !== undefined
                              ? noteDrafts[item.id]
                              : item.notes || ""
                          }
                          onChange={(e) =>
                            setNoteDrafts((prev) => ({
                              ...prev,
                              [item.id]: e.target.value,
                            }))
                          }
                        />
                        <button
                          type="button"
                          className="secondary-button"
                          onClick={() => handleSaveNote(item)}
                        >
                          Save Note
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default DocumentChecklist;
