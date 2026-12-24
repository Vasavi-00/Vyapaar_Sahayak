import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CalendarCheck,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  HelpCircle,
  Play,
  ShieldAlert,
  XCircle,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const STATUS_CONFIG = {
  potentially_applicable: {
    label: "Potentially Applicable",
    className: "eligi-badge applicable",
    icon: CheckCircle2,
  },
  not_currently_applicable: {
    label: "Not Currently Applicable",
    className: "eligi-badge not-applicable",
    icon: XCircle,
  },
  more_information_required: {
    label: "More Information Required",
    className: "eligi-badge more-info",
    icon: HelpCircle,
  },
  official_verification_required: {
    label: "Official Verification Required",
    className: "eligi-badge verify",
    icon: AlertTriangle,
  },
};

function formatKey(key) {
  return key
    .replace(/_inr$/, " (₹)")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function EligibilityResults() {
  const navigate = useNavigate();

  const [results, setResults] = useState([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("eligibility/results/")
      .then((res) => {
        if (!active) return;
        setResults(res.data.results || []);
        setDisclaimer(res.data.disclaimer || "");
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err.response?.data?.error ||
            "Unable to load eligibility results right now."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const runEvaluation = async () => {
    setEvaluating(true);
    setError("");
    try {
      const res = await api.post("eligibility/evaluate/", {});
      setResults(res.data.results || []);
      setDisclaimer(res.data.disclaimer || "");
    } catch (err) {
      setError(
        err.response?.data?.error ||
          "Could not run eligibility check. Please verify your business profile."
      );
    } finally {
      setEvaluating(false);
    }
  };

  const countByStatus = (statusKey) =>
    results.filter((item) => item.result_status === statusKey).length;

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Eligibility Results" />

        <div className="dashboard-content">
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Rule-Based Eligibility Checker</h2>
                <p>
                  Evaluates your business profile against versioned, source-linked
                  government criteria — never AI guesses.
                </p>
              </div>

              <button
                type="button"
                className="voice-start-button"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 7,
                  padding: "11px 16px",
                  borderRadius: 9,
                  border: 0,
                  fontWeight: 600,
                  cursor: "pointer",
                }}
                onClick={runEvaluation}
                disabled={evaluating}
              >
                <Play size={15} />
                {evaluating ? "Checking..." : "Run Eligibility Check"}
              </button>
            </div>

            {results.length > 0 && (
              <div className="eligi-stats-grid">
                <div className="eligi-stat applicable">
                  <strong>{countByStatus("potentially_applicable")}</strong>
                  <span>Potentially Applicable</span>
                </div>
                <div className="eligi-stat more-info">
                  <strong>{countByStatus("more_information_required")}</strong>
                  <span>More Info Required</span>
                </div>
                <div className="eligi-stat verify">
                  <strong>
                    {countByStatus("official_verification_required")}
                  </strong>
                  <span>Official Verification</span>
                </div>
                <div className="eligi-stat not-applicable">
                  <strong>{countByStatus("not_currently_applicable")}</strong>
                  <span>Not Currently Applicable</span>
                </div>
              </div>
            )}

            {error && <div className="error-message">{error}</div>}

            {loading ? (
              <p className="dashboard-message">Loading eligibility results...</p>
            ) : results.length === 0 ? (
              <div className="empty-state">
                <ClipboardCheck
                  size={34}
                  style={{ color: "#2563eb", marginBottom: 8 }}
                />
                <h3>No eligibility check run yet</h3>
                <p>
                  Click <strong>Run Eligibility Check</strong> above to evaluate
                  Udyam, GST, FSSAI, and Shops &amp; Establishments against your
                  business profile.
                </p>
              </div>
            ) : (
              <div className="eligi-cards-list">
                {results.map((item) => {
                  const cfg =
                    STATUS_CONFIG[item.result_status] ||
                    STATUS_CONFIG.official_verification_required;
                  const StatusIcon = cfg.icon;

                  return (
                    <div className="eligi-card" key={item.id || item.service_slug}>
                      <div className="eligi-card-top">
                        <div>
                          <h3>{item.service_name}</h3>
                          {item.classification && (
                            <span className="eligi-classification">
                              {item.classification}
                            </span>
                          )}
                        </div>
                        <span className={cfg.className}>
                          <StatusIcon size={14} /> {cfg.label}
                        </span>
                      </div>

                      <p className="eligi-reason">{item.reason}</p>

                      {item.missing_fields?.length > 0 && (
                        <div className="eligi-missing-box">
                          <strong>Missing information needed:</strong>
                          <ul>
                            {item.missing_fields.map((field) => (
                              <li key={field}>{field}</li>
                            ))}
                          </ul>
                          <button
                            type="button"
                            className="service-link"
                            onClick={() => navigate("/business-profile")}
                          >
                            Update Business Profile <ArrowRight size={14} />
                          </button>
                        </div>
                      )}

                      {item.relevant_business_info &&
                        Object.keys(item.relevant_business_info).length > 0 && (
                          <div className="eligi-info-grid">
                            {Object.entries(item.relevant_business_info).map(
                              ([key, val]) => (
                                <div key={key} className="eligi-info-item">
                                  <span>{formatKey(key)}</span>
                                  <strong>{String(val)}</strong>
                                </div>
                              )
                            )}
                          </div>
                        )}

                      <div className="eligi-rule-meta">
                        <div>
                          {item.rule_applied && (
                            <span>
                              <strong>Rule:</strong> {item.rule_applied.name} (v
                              {item.rule_applied.version})
                            </span>
                          )}
                          {item.last_verified_date && (
                            <span className="service-verified-meta">
                              <CalendarCheck size={13} /> Verified:{" "}
                              {item.last_verified_date}
                            </span>
                          )}
                        </div>

                        <div className="eligi-card-actions">
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={() =>
                              navigate(`/government-services/${item.service_slug}`)
                            }
                          >
                            Service Details <ArrowRight size={14} />
                          </button>
                          <a
                            href={item.source_url || item.official_portal_url}
                            target="_blank"
                            rel="noreferrer"
                            className="service-official-link"
                          >
                            {item.source_label || "Official Source"}{" "}
                            <ExternalLink size={13} />
                          </a>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <div className="dashboard-notice">
            <ShieldAlert size={20} />
            <p>
              {disclaimer ||
                "Eligibility results are preliminary rule-based guidance, not confirmed legal determinations. Always verify current thresholds and exceptions on official government portals."}
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default EligibilityResults;
