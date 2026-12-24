import { useEffect, useState } from "react";
import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function BusinessProfile() {
  const [form, setForm] = useState({
    business_name: "",
    business_type: "manufacturing",
    state: "",
    district: "",
    preferred_language: "en",
  });

  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await api.get("accounts/profile/");
        setForm(response.data);
      } catch {
        setMessage("Unable to load business profile.");
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, []);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    try {
      await api.patch("accounts/profile/", form);
      setMessage("Business profile updated successfully.");
    } catch {
      setMessage("Unable to update business profile.");
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="My Business Profile" />

        {loading ? (
          <p>Loading profile...</p>
        ) : (
          <form className="profile-form" onSubmit={handleSubmit}>
            <label>Business Name</label>
            <input
              name="business_name"
              value={form.business_name}
              onChange={handleChange}
              required
            />

            <label>Business Type</label>
            <select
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

            <label>State</label>
            <input
              name="state"
              value={form.state}
              onChange={handleChange}
              required
            />

            <label>District</label>
            <input
              name="district"
              value={form.district}
              onChange={handleChange}
              required
            />

            <label>Preferred Language</label>
            <select
              name="preferred_language"
              value={form.preferred_language}
              onChange={handleChange}
            >
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="te">Telugu</option>
            </select>

            <button type="submit">Save Changes</button>

            {message && <p>{message}</p>}
          </form>
        )}
      </main>
    </div>
  );
}

export default BusinessProfile;