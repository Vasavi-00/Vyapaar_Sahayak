import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2,
  FileText,
  ShieldCheck,
  Utensils,
  Store,
  ArrowRight,
  RefreshCw,
  Mic,
  MessageSquare,
  ExternalLink,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import VoiceAssistant from "../components/VoiceAssistant";
import ProgressiveProfilePrompt from "../components/ProgressiveProfilePrompt";

import "../App.css";

const SERVICE_META = {
  "udyam-registration": { icon: Building2, color: "blue" },
  "gst-registration": { icon: ShieldCheck, color: "green" },
  "fssai-registration": { icon: Utensils, color: "orange" },
  "shops-and-establishments": { icon: Store, color: "purple" },
};

function Dashboard() {
  const navigate = useNavigate();

  const [business, setBusiness] = useState(null);
  const [recentChats, setRecentChats] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const [profileRes, convRes] = await Promise.all([
        api.get("accounts/profile/"),
        api.get("assistant/conversations/").catch(() => ({ data: [] })),
      ]);

      setBusiness(profileRes.data);
      const chats = Array.isArray(convRes.data)
        ? convRes.data
        : convRes.data?.results || [];
      setRecentChats(chats.slice(0, 3));
    } catch (err) {
      console.error("Dashboard profile error:", err);

      if (err.response?.status === 401) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        navigate("/login", { replace: true });
        return;
      }

      setError(
        err.response?.data?.message ||
          "Unable to load your business information. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [navigate]);

  useEffect(() => {
    let active = true;

    Promise.all([
      api.get("accounts/profile/"),
      api.get("assistant/conversations/").catch(() => ({ data: [] })),
    ])
      .then(([profileRes, convRes]) => {
        if (!active) return;
        setBusiness(profileRes.data);
        const chats = Array.isArray(convRes.data)
          ? convRes.data
          : convRes.data?.results || [];
        setRecentChats(chats.slice(0, 3));
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        console.error("Dashboard profile error:", err);

        if (err.response?.status === 401) {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          navigate("/login", { replace: true });
          return;
        }

        setError(
          err.response?.data?.message ||
            "Unable to load your business information. Please try again."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [navigate]);

  const businessType = (value) => {
    if (!value) return "Not provided";
    return value.charAt(0).toUpperCase() + value.slice(1);
  };

  const recommendations = business?.recommendations || [];
  const completionPct = business?.completion_percentage ?? 0;

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Dashboard" />

        <div className="dashboard-content">
          {/* Welcome banner */}
          <section className="dashboard-welcome welcome-flex">
            <div>
              <h1>
                Welcome
                {business?.user?.first_name
                  ? `, ${business.user.first_name}`
                  : " to Vyapaar Sahayak"}{" "}
                👋
              </h1>
              <p>
                Your AI-powered navigator for government registrations,
                eligibility checks, and MSME compliance.
              </p>
            </div>
            <button
              type="button"
              className="welcome-cta"
              onClick={() => navigate("/assistant")}
            >
              <Mic size={17} /> Start Voice Assistant
            </button>
          </section>

          {/* Business summary & completion */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Your Business Profile</h2>
                <p>Profile completion: {completionPct}%</p>
              </div>

              <button
                type="button"
                className="secondary-button"
                onClick={() => navigate("/business-profile")}
              >
                Edit Profile <ArrowRight size={16} />
              </button>
            </div>

            {loading ? (
              <div className="dashboard-message">
                Loading business information...
              </div>
            ) : error ? (
              <div className="dashboard-error">
                <p>{error}</p>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={fetchDashboardData}
                >
                  <RefreshCw size={16} /> Retry
                </button>
              </div>
            ) : business ? (
              <>
                <div className="progress-track" style={{ marginBottom: 18 }}>
                  <div
                    className="progress-fill"
                    style={{ width: `${completionPct}%` }}
                  />
                </div>

                <div className="business-info-grid">
                  <div className="business-info-card">
                    <span>Business Name</span>
                    <h3>{business.business_name}</h3>
                  </div>

                  <div className="business-info-card">
                    <span>Business Type</span>
                    <h3>{businessType(business.business_type)}</h3>
                  </div>

                  <div className="business-info-card">
                    <span>Location</span>
                    <h3>
                      {business.district}, {business.state}
                    </h3>
                  </div>

                  <div className="business-info-card">
                    <span>Language</span>
                    <h3>
                      {business.preferred_language === "hi"
                        ? "Hindi"
                        : business.preferred_language === "te"
                        ? "Telugu"
                        : "English"}
                    </h3>
                  </div>
                </div>

                <ProgressiveProfilePrompt
                  nextQuestion={business.next_question}
                  completionPercentage={completionPct}
                  onSaved={(updatedProfile) => setBusiness(updatedProfile)}
                />
              </>
            ) : null}
          </section>

          {/* Personalized recommended services */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Recommended Government Services</h2>
                <p>
                  Preliminary suggestions tailored to your business profile.
                  Always verify officially.
                </p>
              </div>

              <button
                type="button"
                className="secondary-button"
                onClick={() => navigate("/government-services")}
              >
                View All <ArrowRight size={16} />
              </button>
            </div>

            <div className="services-grid">
              {recommendations.map((service) => {
                const meta = SERVICE_META[service.slug] || {
                  icon: Building2,
                  color: "blue",
                };
                const Icon = meta.icon;

                return (
                  <div className="service-card" key={service.slug}>
                    <div className={`service-icon ${meta.color}`}>
                      <Icon size={24} />
                    </div>

                    <div className="service-card-content">
                      <div className="service-card-top">
                        <h3>{service.name}</h3>
                        <span
                          className={
                            service.priority === "high"
                              ? "service-status available"
                              : "service-status coming-soon"
                          }
                        >
                          {service.relevance}
                        </span>
                      </div>

                      <p>{service.reason}</p>

                      <div className="service-card-links">
                        <button
                          type="button"
                          className="service-link"
                          onClick={() =>
                            navigate(`/government-services/${service.slug}`)
                          }
                        >
                          Explore <ArrowRight size={15} />
                        </button>
                        {service.official_url && (
                          <a
                            href={service.official_url}
                            target="_blank"
                            rel="noreferrer"
                            className="service-official-link"
                          >
                            Official Portal <ExternalLink size={13} />
                          </a>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Recent conversations */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Recent Conversations</h2>
                <p>Resume your saved voice and text guidance sessions.</p>
              </div>

              <button
                type="button"
                className="secondary-button"
                onClick={() => navigate("/conversations")}
              >
                All History <ArrowRight size={16} />
              </button>
            </div>

            {recentChats.length === 0 ? (
              <div className="application-overview">
                <div className="application-icon">
                  <MessageSquare size={26} />
                </div>
                <div>
                  <h3>No conversations yet</h3>
                  <p>
                    Use the voice or text assistant below to ask about Udyam,
                    GST, FSSAI, or business licenses.
                  </p>
                </div>
              </div>
            ) : (
              <div className="recent-chats-grid">
                {recentChats.map((chat) => (
                  <div
                    className="recent-chat-card"
                    key={chat.id}
                    onClick={() =>
                      navigate(`/assistant?conversation=${chat.id}`)
                    }
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter")
                        navigate(`/assistant?conversation=${chat.id}`);
                    }}
                  >
                    <strong>{chat.title}</strong>
                    <p>{chat.last_message?.content || "Empty conversation"}</p>
                    <span>
                      {chat.language.toUpperCase()} · {chat.message_count || 0}{" "}
                      messages
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Applications overview */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>My Applications</h2>
                <p>Keep track of your government service activities.</p>
              </div>

              <button
                type="button"
                className="secondary-button"
                onClick={() => navigate("/applications")}
              >
                View Applications <ArrowRight size={16} />
              </button>
            </div>

            <div className="application-overview">
              <div className="application-icon">
                <FileText size={28} />
              </div>

              <div>
                <h3>Manage your applications in one place</h3>
                <p>
                  Your prepared checklists, registration guidance, and
                  application progress will appear here.
                </p>
              </div>
            </div>
          </section>

          {/* Quick embedded voice assistant */}
          <section className="dashboard-section">
            <VoiceAssistant />
          </section>

          {/* Information notice */}
          <div className="dashboard-notice">
            <ShieldCheck size={20} />
            <p>
              Vyapaar Sahayak provides guidance and preparation assistance.
              Actual registrations and submissions must be completed through the
              relevant official government portals.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Dashboard;
