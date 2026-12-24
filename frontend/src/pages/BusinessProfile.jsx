import { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const INITIAL_FORM = {
  business_name: "",
  business_type: "manufacturing",
  business_activity: "",
  sector_classification: "",
  state: "",
  district: "",
  establishment_status: "",
  approximate_investment: "",
  employee_count: "",
  annual_turnover_range: "",
  establishment_date: "",
  interstate_supply: "",
  online_selling: "",
  food_business_subtype: "",
  preferred_language: "en",
};

function toFormState(data) {
  return {
    business_name: data.business_name || "",
    business_type: data.business_type || "manufacturing",
    business_activity: data.business_activity || "",
    sector_classification: data.sector_classification || "",
    state: data.state || "",
    district: data.district || "",
    establishment_status: data.establishment_status || "",
    approximate_investment:
      data.approximate_investment !== null && data.approximate_investment !== undefined
        ? String(data.approximate_investment)
        : "",
    employee_count:
      data.employee_count !== null && data.employee_count !== undefined
        ? String(data.employee_count)
        : "",
    annual_turnover_range: data.annual_turnover_range || "",
    establishment_date: data.establishment_date || "",
    interstate_supply:
      data.interstate_supply === true
        ? "true"
        : data.interstate_supply === false
        ? "false"
        : "",
    online_selling:
      data.online_selling === true
        ? "true"
        : data.online_selling === false
        ? "false"
        : "",
    food_business_subtype: data.food_business_subtype || "",
    preferred_language: data.preferred_language || "en",
  };
}

function BusinessProfile() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [completion, setCompletion] = useState(0);
  const [missingFields, setMissingFields] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .get("accounts/profile/")
      .then((res) => {
        if (!active) return;
        setForm(toFormState(res.data));
        setCompletion(res.data.completion_percentage || 0);
        setMissingFields(res.data.missing_fields || []);
      })
      .catch(() => {
        if (active) setError("Unable to load business profile.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setSaving(true);

    const payload = {
      business_name: form.business_name.trim(),
      business_type: form.business_type,
      business_activity: form.business_activity.trim(),
      sector_classification: form.sector_classification,
      state: form.state.trim(),
      district: form.district.trim(),
      establishment_status: form.establishment_status,
      approximate_investment:
        form.approximate_investment === "" ? null : Number(form.approximate_investment),
      employee_count:
        form.employee_count === "" ? null : Number(form.employee_count),
      annual_turnover_range: form.annual_turnover_range,
      establishment_date:
        form.establishment_date === "" ? null : form.establishment_date,
      interstate_supply:
        form.interstate_supply === "" ? null : form.interstate_supply === "true",
      online_selling:
        form.online_selling === "" ? null : form.online_selling === "true",
      food_business_subtype: form.food_business_subtype,
      preferred_language: form.preferred_language,
    };

    try {
      const res = await api.patch("accounts/profile/", payload);
      setForm(toFormState(res.data));
      setCompletion(res.data.completion_percentage || 0);
      setMissingFields(res.data.missing_fields || []);
      setMessage("Business profile updated successfully.");
    } catch (err) {
      const data = err.response?.data;
      if (data && typeof data === "object") {
        const firstErr = Object.values(data).flat()[0];
        setError(
          typeof firstErr === "string"
            ? firstErr
            : "Unable to update business profile."
        );
      } else {
        setError("Unable to update business profile.");
      }
    } finally {
      setSaving(false);
    }
  };

  const showFoodCategory =
    form.business_type === "food" ||
    /food|restaurant|bakery|catering|cafe|sweet|dairy|hotel/i.test(
      form.business_activity
    );

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="My Business Profile" />

        {loading ? (
          <p className="dashboard-message">Loading profile...</p>
        ) : (
          <div className="profile-page-grid">
            <div className="dashboard-section profile-completion-box">
              <div className="completion-header">
                <h3>Profile Completion</h3>
                <span>{completion}%</span>
              </div>
              <div className="progress-track">
                <div
                  className="progress-fill"
                  style={{ width: `${completion}%` }}
                />
              </div>
              {missingFields.length > 0 ? (
                <div className="missing-fields-list">
                  <p>Still needed for accurate eligibility checks:</p>
                  <ul>
                    {missingFields.map((item) => (
                      <li key={item.field}>{item.label}</li>
                    ))}
                  </ul>
                </div>
              ) : (
                <p className="dashboard-message">
                  All core business details are complete.
                </p>
              )}

              <div className="profile-safety-note">
                <ShieldAlert size={18} />
                <p>
                  Never enter Aadhaar numbers, OTPs, passwords, or bank
                  credentials in Vyapaar Sahayak.
                </p>
              </div>
            </div>

            <form className="profile-form extended" onSubmit={handleSubmit}>
              <h3 className="profile-section-title">Basic Information</h3>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="business_name">Business Name</label>
                  <input
                    id="business_name"
                    name="business_name"
                    value={form.business_name}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="preferred_language">Preferred Language</label>
                  <select
                    id="preferred_language"
                    name="preferred_language"
                    value={form.preferred_language}
                    onChange={handleChange}
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi (हिन्दी)</option>
                    <option value="te">Telugu (తెలుగు)</option>
                  </select>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="business_type">Business Type</label>
                  <select
                    id="business_type"
                    name="business_type"
                    value={form.business_type}
                    onChange={handleChange}
                  >
                    <option value="manufacturing">Manufacturing</option>
                    <option value="trading">Trading</option>
                    <option value="services">Services</option>
                    <option value="retail">Retail</option>
                    <option value="food">Food Business</option>
                    <option value="other">Other</option>
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="sector_classification">
                    Sector Classification
                  </label>
                  <select
                    id="sector_classification"
                    name="sector_classification"
                    value={form.sector_classification}
                    onChange={handleChange}
                  >
                    <option value="">Select classification...</option>
                    <option value="manufacturing">Manufacturing</option>
                    <option value="trading">Trading</option>
                    <option value="services">Services</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="business_activity">Business Activity</label>
                <input
                  id="business_activity"
                  name="business_activity"
                  value={form.business_activity}
                  onChange={handleChange}
                  placeholder="e.g., Bakery and catering, wholesale garments, IT services"
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="state">State</label>
                  <input
                    id="state"
                    name="state"
                    value={form.state}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="district">District</label>
                  <input
                    id="district"
                    name="district"
                    value={form.district}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>

              <h3 className="profile-section-title">Scale & Establishment</h3>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="establishment_status">
                    Establishment Status
                  </label>
                  <select
                    id="establishment_status"
                    name="establishment_status"
                    value={form.establishment_status}
                    onChange={handleChange}
                  >
                    <option value="">Select status...</option>
                    <option value="planning">Planning to Start</option>
                    <option value="newly_started">
                      Newly Started (Under 1 Year)
                    </option>
                    <option value="existing">Existing / Operating</option>
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="establishment_date">
                    Establishment Date (if applicable)
                  </label>
                  <input
                    id="establishment_date"
                    type="date"
                    name="establishment_date"
                    value={form.establishment_date}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="approximate_investment">
                    Approx. Investment (₹ INR)
                  </label>
                  <input
                    id="approximate_investment"
                    type="number"
                    min="0"
                    step="0.01"
                    name="approximate_investment"
                    value={form.approximate_investment}
                    onChange={handleChange}
                    placeholder="e.g., 500000"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="employee_count">Employee Count</label>
                  <input
                    id="employee_count"
                    type="number"
                    min="0"
                    name="employee_count"
                    value={form.employee_count}
                    onChange={handleChange}
                    placeholder="e.g., 5"
                  />
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="annual_turnover_range">
                  Annual Turnover Range
                </label>
                <select
                  id="annual_turnover_range"
                  name="annual_turnover_range"
                  value={form.annual_turnover_range}
                  onChange={handleChange}
                >
                  <option value="">Select turnover range...</option>
                  <option value="below_20l">Below ₹20 Lakh</option>
                  <option value="20l_to_40l">₹20 Lakh – ₹40 Lakh</option>
                  <option value="40l_to_1_5cr">₹40 Lakh – ₹1.5 Crore</option>
                  <option value="1_5cr_to_5cr">₹1.5 Crore – ₹5 Crore</option>
                  <option value="5cr_to_50cr">₹5 Crore – ₹50 Crore</option>
                  <option value="50cr_to_250cr">₹50 Crore – ₹250 Crore</option>
                  <option value="above_250cr">Above ₹250 Crore</option>
                </select>
              </div>

              <h3 className="profile-section-title">Operational Details</h3>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="interstate_supply">
                    Interstate Supplies / Sales?
                  </label>
                  <select
                    id="interstate_supply"
                    name="interstate_supply"
                    value={form.interstate_supply}
                    onChange={handleChange}
                  >
                    <option value="">Not sure / Select...</option>
                    <option value="true">Yes</option>
                    <option value="false">No</option>
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="online_selling">
                    Sell Online / E-Commerce?
                  </label>
                  <select
                    id="online_selling"
                    name="online_selling"
                    value={form.online_selling}
                    onChange={handleChange}
                  >
                    <option value="">Not sure / Select...</option>
                    <option value="true">Yes</option>
                    <option value="false">No</option>
                  </select>
                </div>
              </div>

              {showFoodCategory && (
                <div className="form-group">
                  <label htmlFor="food_business_subtype">
                    Food Business Category (for FSSAI)
                  </label>
                  <select
                    id="food_business_subtype"
                    name="food_business_subtype"
                    value={form.food_business_subtype}
                    onChange={handleChange}
                  >
                    <option value="">Select category...</option>
                    <option value="petty_retail">
                      Petty Retailer / Hawker / Small Stall
                    </option>
                    <option value="home_based">Home-Based Food Business</option>
                    <option value="restaurant">
                      Restaurant / Cafe / Eatery
                    </option>
                    <option value="catering">Catering Service</option>
                    <option value="manufacturing">
                      Food Manufacturing / Processing
                    </option>
                    <option value="wholesale_distribution">
                      Wholesale / Distribution / Storage
                    </option>
                    <option value="not_applicable">Not Applicable</option>
                  </select>
                </div>
              )}

              {message && <div className="success-message">{message}</div>}
              {error && <div className="error-message">{error}</div>}

              <button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save Changes"}
              </button>
            </form>
          </div>
        )}
      </main>
    </div>
  );
}

export default BusinessProfile;
