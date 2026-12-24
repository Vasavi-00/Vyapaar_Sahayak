import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  CalendarCheck,
  ExternalLink,
  Landmark,
  RefreshCw,
  Search,
  ShieldCheck,
  Store,
  Utensils,
} from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const CATEGORY_OPTIONS = [
  { value: "", label: "All Categories" },
  { value: "registration", label: "Business Registration" },
  { value: "tax", label: "Tax" },
  { value: "licensing", label: "Licensing" },
  { value: "labor", label: "Labor & Workplace" },
  { value: "scheme", label: "Schemes & Subsidies" },
];

const SLUG_ICON = {
  "udyam-registration": { icon: Building2, color: "blue" },
  "gst-registration": { icon: ShieldCheck, color: "green" },
  "fssai-registration": { icon: Utensils, color: "orange" },
  "shops-and-establishments": { icon: Store, color: "purple" },
};

function getLocalized(item, field, lang) {
  if (lang === "hi" && item[`${field}_hi`]) return item[`${field}_hi`];
  if (lang === "te" && item[`${field}_te`]) return item[`${field}_te`];
  return item[field];
}

function GovernmentServices() {
  const navigate = useNavigate();

  const [services, setServices] = useState([]);
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("accounts/profile/")
      .then((res) => {
        if (active && res.data?.preferred_language) {
          setPreferredLanguage(res.data.preferred_language);
        }
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;

    const params = {};
    if (search.trim()) params.search = search.trim();
    if (category) params.category = category;
    if (statusFilter) params.status = statusFilter;

    api
      .get("services/", { params })
      .then((res) => {
        if (!active) return;
        const items = Array.isArray(res.data)
          ? res.data
          : res.data.results || [];
        setServices(items);
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err.response?.data?.error ||
            "Unable to load government services right now."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [search, category, statusFilter]);

  const reload = async () => {
    setLoading(true);
    setError("");
    try {
      const params = {};
      if (search.trim()) params.search = search.trim();
      if (category) params.category = category;
      if (statusFilter) params.status = statusFilter;

      const res = await api.get("services/", { params });
      const items = Array.isArray(res.data)
        ? res.data
        : res.data.results || [];
      setServices(items);
    } catch {
      setError("Unable to load government services right now.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Government Services" />

        <div className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Explore Registrations, Licenses & Schemes</h2>
              <p>
                Official government portals, requirements, and verified source
                references for Indian MSMEs.
              </p>
            </div>
            <div className="voice-language">
              <label htmlFor="svc-lang">View language</label>
              <select
                id="svc-lang"
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value)}
              >
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="te">Telugu (తెలుగు)</option>
              </select>
            </div>
          </div>

          <div className="services-filter-bar">
            <div className="services-search-wrap">
              <Search size={16} className="services-search-icon" />
              <input
                type="search"
                placeholder="Search Udyam, GST, FSSAI, Shops..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by availability"
            >
              <option value="">All Statuses</option>
              <option value="available">Available Now</option>
              <option value="coming_soon">Coming Soon</option>
            </select>
          </div>

          <div className="category-chips">
            {CATEGORY_OPTIONS.map((opt) => (
              <button
                key={opt.value || "all"}
                type="button"
                className={category === opt.value ? "chip active" : "chip"}
                onClick={() => setCategory(opt.value)}
              >
                {opt.label}
              </button>
            ))}
          </div>

          {loading ? (
            <p className="dashboard-message">Loading government services...</p>
          ) : error ? (
            <div className="dashboard-error">
              <p>{error}</p>
              <button type="button" className="secondary-button" onClick={reload}>
                <RefreshCw size={16} /> Retry
              </button>
            </div>
          ) : services.length === 0 ? (
            <div className="empty-state">
              <h3>No matching services found</h3>
              <p>Try clearing your search query or choosing a different category.</p>
            </div>
          ) : (
            <div className="services-grid">
              {services.map((service) => {
                const meta = SLUG_ICON[service.slug] || {
                  icon: Landmark,
                  color: "blue",
                };
                const Icon = meta.icon;
                const isAvailable = service.availability_status === "available";

                return (
                  <div className="service-card" key={service.slug}>
                    <div className="service-card-top">
                      <div className={`service-icon ${meta.color}`}>
                        <Icon size={22} />
                      </div>
                      <span
                        className={
                          isAvailable
                            ? "service-status available"
                            : "service-status coming-soon"
                        }
                      >
                        {isAvailable ? "Available" : "Coming Soon"}
                      </span>
                    </div>

                    <div className="service-card-content">
                      <span className="service-category-tag">
                        {service.category_label}
                      </span>
                      <h3>{getLocalized(service, "name", preferredLanguage)}</h3>
                      <p>
                        {getLocalized(
                          service,
                          "short_description",
                          preferredLanguage
                        )}
                      </p>

                      {service.last_verified_date && (
                        <span className="service-verified-meta">
                          <CalendarCheck size={13} /> Verified:{" "}
                          {service.last_verified_date}
                        </span>
                      )}

                      <div className="service-card-links">
                        <button
                          type="button"
                          className="service-link"
                          onClick={() =>
                            navigate(`/government-services/${service.slug}`)
                          }
                        >
                          View Details <ArrowRight size={15} />
                        </button>

                        {service.official_portal_url && (
                          <a
                            href={service.official_portal_url}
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
          )}
        </div>
      </main>
    </div>
  );
}

export default GovernmentServices;
