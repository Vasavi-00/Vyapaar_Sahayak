import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CalendarCheck,
  CheckCircle2,
  ExternalLink,
  FileText,
  Info,
  Mic,
  ShieldAlert,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function ServiceDetails() {
  const { slug } = useParams();
  const navigate = useNavigate();

  const [service, setService] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get(`services/${slug}/`)
      .then((res) => {
        if (!active) return;
        setService(res.data);
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err.response?.status === 404
            ? "Government service not found."
            : "Unable to load service details."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [slug]);

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Service Details" />

        <button
          type="button"
          className="back-link-button"
          onClick={() => navigate("/government-services")}
        >
          <ArrowLeft size={16} /> Back to Government Services
        </button>

        {loading ? (
          <p className="dashboard-message">Loading service details...</p>
        ) : error ? (
          <div className="dashboard-error">
            <p>{error}</p>
          </div>
        ) : service ? (
          <div className="dashboard-content">
            {/* Hero summary */}
            <section className="dashboard-section service-detail-hero">
              <div>
                <div className="service-detail-badges">
                  <span className="service-category-tag">
                    {service.category_label}
                  </span>
                  <span
                    className={
                      service.availability_status === "available"
                        ? "service-status available"
                        : "service-status coming-soon"
                    }
                  >
                    {service.availability_status === "available"
                      ? "Available"
                      : "Coming Soon"}
                  </span>
                  {service.last_verified_date && (
                    <span className="service-verified-meta">
                      <CalendarCheck size={13} /> Verified:{" "}
                      {service.last_verified_date}
                    </span>
                  )}
                </div>

                <h1>{service.name}</h1>
                <p className="service-detail-lead">
                  {service.detailed_description || service.short_description}
                </p>

                {service.applicable_categories?.length > 0 && (
                  <div className="category-chips" style={{ marginTop: 12 }}>
                    {service.applicable_categories.map((cat) => (
                      <span className="chip static" key={cat}>
                        {cat.charAt(0).toUpperCase() + cat.slice(1)}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="service-detail-actions">
                <a
                  href={service.official_portal_url}
                  target="_blank"
                  rel="noreferrer"
                  className="voice-start-button link-btn"
                >
                  Open Official Portal <ExternalLink size={15} />
                </a>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => navigate("/eligibility")}
                >
                  <CheckCircle2 size={15} /> Check My Eligibility
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => navigate(`/documents?service=${service.slug}`)}
                >
                  <FileText size={15} /> Prepare Checklist
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={async () => {
                    try {
                      await api.post("applications/", {
                        service_slug: service.slug,
                      });
                      navigate("/applications");
                    } catch {
                      navigate("/applications");
                    }
                  }}
                >
                  <CheckCircle2 size={15} /> Start Workflow
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => navigate("/assistant")}
                >
                  <Mic size={15} /> Ask AI Assistant
                </button>
              </div>
            </section>

            {/* Eligibility, Fees & Processing */}
            <section className="detail-two-col">
              <div className="dashboard-section">
                <h2>Eligibility Overview</h2>
                <p className="detail-body">
                  {service.eligibility_summary ||
                    "Detailed eligibility criteria will be verified and added soon. Check the official portal."}
                </p>
                {service.verification_notes && (
                  <div className="dashboard-notice" style={{ marginTop: 12 }}>
                    <Info size={18} />
                    <p>{service.verification_notes}</p>
                  </div>
                )}
              </div>

              <div className="dashboard-section">
                <h2>Fees & Processing</h2>
                <div className="detail-fact">
                  <span>Government Fee</span>
                  <p>{service.fees_info}</p>
                </div>
                <div className="detail-fact">
                  <span>Processing Information</span>
                  <p>{service.processing_info}</p>
                </div>
                <p className="detail-disclaimer">
                  Vyapaar Sahayak does not submit applications on your behalf.
                  Always complete official filings directly on the .gov.in portal.
                </p>
              </div>
            </section>

            {/* Required Information */}
            {service.required_information?.length > 0 && (
              <section className="dashboard-section">
                <h2>Information You Will Need</h2>
                <ul className="detail-checklist">
                  {service.required_information.map((item, idx) => (
                    <li key={idx}>
                      <CheckCircle2 size={16} />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {/* Step-by-step Guide */}
            {service.step_by_step_guide?.length > 0 && (
              <section className="dashboard-section">
                <h2>Step-by-Step Official Process</h2>
                <div className="steps-grid">
                  {service.step_by_step_guide.map((step) => (
                    <div className="step-card" key={step.step}>
                      <span className="step-number">{step.step}</span>
                      <div>
                        <h3>{step.title}</h3>
                        <p>{step.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Document Requirements */}
            {service.document_requirements?.length > 0 && (
              <section className="dashboard-section">
                <div className="section-heading">
                  <div>
                    <h2>Document Requirements</h2>
                    <p>
                      Distinguished between mandatory and conditional documents.
                    </p>
                  </div>
                </div>

                <div className="doc-req-list">
                  {service.document_requirements.map((doc) => (
                    <div className="doc-req-card" key={doc.id}>
                      <div className="doc-req-top">
                        <div className="doc-req-title">
                          <FileText size={17} />
                          <h3>{doc.name}</h3>
                        </div>
                        <div className="doc-req-badges">
                          <span
                            className={
                              doc.requirement_type === "mandatory"
                                ? "req-badge mandatory"
                                : "req-badge conditional"
                            }
                          >
                            {doc.requirement_type === "mandatory"
                              ? "Mandatory"
                              : "Conditional"}
                          </span>
                          {doc.is_sensitive && (
                            <span className="req-badge sensitive">
                              <ShieldAlert size={12} /> Official Portal Only
                            </span>
                          )}
                        </div>
                      </div>
                      <p>{doc.reason}</p>
                      {doc.condition_description && (
                        <small className="doc-meta">
                          <strong>When required:</strong>{" "}
                          {doc.condition_description}
                        </small>
                      )}
                      {doc.accepted_formats && (
                        <small className="doc-meta">
                          <strong>Accepted format:</strong>{" "}
                          {doc.accepted_formats}
                        </small>
                      )}
                      {doc.instructions && (
                        <small className="doc-meta">{doc.instructions}</small>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Official Sources */}
            {service.sources?.length > 0 && (
              <section className="dashboard-section">
                <h2>Official Sources & References</h2>
                <div className="sources-list">
                  {service.sources.map((src) => (
                    <a
                      key={src.id}
                      href={src.url}
                      target="_blank"
                      rel="noreferrer"
                      className="source-item"
                    >
                      <div>
                        <strong>{src.title}</strong>
                        <span>
                          {src.source_type.replace(/_/g, " ")}
                          {src.last_verified_date
                            ? ` · Verified ${src.last_verified_date}`
                            : ""}
                        </span>
                      </div>
                      <ExternalLink size={16} />
                    </a>
                  ))}
                </div>
              </section>
            )}
          </div>
        ) : null}
      </main>
    </div>
  );
}

export default ServiceDetails;
