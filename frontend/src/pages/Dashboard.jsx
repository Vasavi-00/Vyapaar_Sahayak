
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2,
  FileText,
  ShieldCheck,
  Utensils,
  Store,
  ArrowRight,
  RefreshCw,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import VoiceAssistant from "../components/VoiceAssistant";

import "../App.css";

function Dashboard() {
  const navigate = useNavigate();

  const [business, setBusiness] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchBusinessProfile();
  }, []);

  const fetchBusinessProfile = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("accounts/profile/");
      setBusiness(response.data);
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
  };

  const services = [
    {
      title: "Udyam Registration",
      description:
        "Register your Micro, Small or Medium Enterprise through the official Udyam process.",
      icon: Building2,
      status: "Available",
      color: "blue",
      path: "/government-services",
    },
    {
      title: "GST Registration",
      description:
        "Understand GST registration requirements and prepare your document checklist.",
      icon: ShieldCheck,
      status: "Coming Soon",
      color: "green",
      path: "/government-services",
    },
    {
      title: "FSSAI Registration",
      description:
        "Explore food business registration and licensing requirements.",
      icon: Utensils,
      status: "Coming Soon",
      color: "orange",
      path: "/government-services",
    },
    {
      title: "Shops and Establishments",
      description:
        "Understand the registration requirements applicable to your business.",
      icon: Store,
      status: "Coming Soon",
      color: "purple",
      path: "/government-services",
    },
  ];

  const businessType = (value) => {
    if (!value) return "Not provided";

    return value.charAt(0).toUpperCase() + value.slice(1);
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Dashboard" />

        <div className="dashboard-content">
          {/* Welcome section */}
          <section className="dashboard-welcome">
            <div>
              <h1>Welcome to Vyapaar Sahayak 👋</h1>
              <p>
                Your AI-powered assistant for understanding government
                registrations, approvals and business compliance.
              </p>
            </div>
          </section>

          {/* Business information */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Your Business Profile</h2>
                <p>Your registered business information.</p>
              </div>

              <button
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
                  className="secondary-button"
                  onClick={fetchBusinessProfile}
                >
                  <RefreshCw size={16} /> Retry
                </button>
              </div>
            ) : business ? (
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
                  <span>State</span>
                  <h3>{business.state}</h3>
                </div>

                <div className="business-info-card">
                  <span>District</span>
                  <h3>{business.district}</h3>
                </div>
              </div>
            ) : null}
          </section>

          {/* Government services */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>Government Services</h2>
                <p>
                  Explore registrations and compliance services for your
                  business.
                </p>
              </div>

              <button
                className="secondary-button"
                onClick={() => navigate("/government-services")}
              >
                View All <ArrowRight size={16} />
              </button>
            </div>

            <div className="services-grid">
              {services.map((service) => {
                const Icon = service.icon;

                return (
                  <div className="service-card" key={service.title}>
                    <div className={`service-icon ${service.color}`}>
                      <Icon size={24} />
                    </div>

                    <div className="service-card-content">
                      <div className="service-card-top">
                        <h3>{service.title}</h3>

                        <span
                          className={
                            service.status === "Available"
                              ? "service-status available"
                              : "service-status coming-soon"
                          }
                        >
                          {service.status}
                        </span>
                      </div>

                      <p>{service.description}</p>

                      <button
                        className="service-link"
                        onClick={() => navigate(service.path)}
                      >
                        Explore Service <ArrowRight size={16} />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Applications overview */}
          <section className="dashboard-section">
            <div className="section-heading">
              <div>
                <h2>My Applications</h2>
                <p>Keep track of your government service activities.</p>
              </div>

              <button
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
                  Your prepared checklists, registration guidance and
                  application progress will appear here.
                </p>
              </div>
            </div>
          </section>

          {/* Voice assistant */}
          <section className="dashboard-section">
            <VoiceAssistant />
          </section>

          {/* Information notice */}
          <div className="dashboard-notice">
            <ShieldCheck size={20} />
            <p>
              Vyapaar Sahayak provides guidance and preparation assistance.
              Actual registrations and submissions must be completed through
              the relevant official government portals.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Dashboard;
