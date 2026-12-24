
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import "../App.css";

function AuthPage({ initialMode = "login" }) {
  const navigate = useNavigate();

  const [mode, setMode] = useState(initialMode);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const initialForm = {
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    business_name: "",
    business_type: "manufacturing",
    state: "",
    district: "",
    preferred_language: "en",
  };

  const [form, setForm] = useState(initialForm);

  // Handle input changes
  const handleChange = (e) => {
    const { name, value } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  // Switch between login and registration
  const switchMode = (selectedMode) => {
    setMode(selectedMode);
    setError("");
    setMessage("");
  };

  // Register new user
  const handleRegister = async (e) => {
    e.preventDefault();

    setLoading(true);
    setError("");
    setMessage("");

    try {
      const response = await api.post(
        "accounts/register/",
        form
      );

      console.log("Registration successful:", response.data);

      setMessage("Account created successfully! Please log in.");
      setMode("login");

      setForm(initialForm);
    } catch (err) {
      console.error(
        "Registration error:",
        err.response?.data || err
      );

      const responseData = err.response?.data;

      if (responseData && typeof responseData === "object") {
        const firstError = Object.values(responseData).flat()[0];

        setError(
          typeof firstError === "string"
            ? firstError
            : "Registration failed. Please check your details."
        );
      } else {
        setError("Unable to connect to the server. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  // Login existing user
  const handleLogin = async (e) => {
    e.preventDefault();

    setLoading(true);
    setError("");
    setMessage("");

    try {
      // Clear any previous tokens
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");

      const response = await api.post(
        "accounts/login/",
        {
          username: form.email.trim().toLowerCase(),
          password: form.password,
        }
      );

      console.log("Login successful");

      // Verify that both tokens were returned
      if (!response.data.access || !response.data.refresh) {
        throw new Error("JWT tokens were not returned by the server.");
      }

      // Store the correct tokens separately
      localStorage.setItem(
        "access_token",
        response.data.access
      );

      localStorage.setItem(
        "refresh_token",
        response.data.refresh
      );

      // Navigate to dashboard
      navigate("/dashboard", { replace: true });

    } catch (err) {
      console.error(
        "Login error:",
        err.response?.data || err.message || err
      );

      setError(
        err.response?.status === 401
          ? "Invalid email or password."
          : "Login failed. Please check your details and try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">

        {/* Header */}
        <div className="auth-header">
          <h1>Vyapaar Sahayak</h1>
          <p>Your AI-powered Business Assistant</p>
        </div>

        {/* Login and Register Tabs */}
        <div className="auth-tabs">
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => switchMode("login")}
          >
            Login
          </button>

          <button
            type="button"
            className={mode === "register" ? "active" : ""}
            onClick={() => switchMode("register")}
          >
            Register
          </button>
        </div>

        {/* Success Message */}
        {message && (
          <div className="success-message">
            {message}
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* Authentication Form */}
        <form
          onSubmit={
            mode === "login"
              ? handleLogin
              : handleRegister
          }
        >

          {mode === "register" && (
            <>
              <h2>Create Your Account</h2>

              <div className="form-row">
                <div className="form-group">
                  <label>First Name</label>
                  <input
                    type="text"
                    name="first_name"
                    value={form.first_name}
                    onChange={handleChange}
                    placeholder="Enter first name"
                    required
                  />
                </div>

                <div className="form-group">
                  <label>Last Name</label>
                  <input
                    type="text"
                    name="last_name"
                    value={form.last_name}
                    onChange={handleChange}
                    placeholder="Enter last name"
                  />
                </div>
              </div>
            </>
          )}

          {/* Email */}
          <div className="form-group">
            <label>Email Address</label>
            <input
              type="email"
              name="email"
              value={form.email}
              onChange={handleChange}
              placeholder="Enter your email"
              autoComplete="email"
              required
            />
          </div>

          {/* Password */}
          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              name="password"
              value={form.password}
              onChange={handleChange}
              placeholder="Enter your password"
              autoComplete={
                mode === "login"
                  ? "current-password"
                  : "new-password"
              }
              minLength={8}
              required
            />
          </div>

          {/* Business Registration Fields */}
          {mode === "register" && (
            <>
              <h3>Business Information</h3>

              <div className="form-group">
                <label>Business Name</label>
                <input
                  type="text"
                  name="business_name"
                  value={form.business_name}
                  onChange={handleChange}
                  placeholder="Enter business name"
                  required
                />
              </div>

              <div className="form-group">
                <label>Business Type</label>
                <select
                  name="business_type"
                  value={form.business_type}
                  onChange={handleChange}
                  required
                >
                  <option value="manufacturing">
                    Manufacturing
                  </option>

                  <option value="trading">
                    Trading
                  </option>

                  <option value="services">
                    Services
                  </option>

                  <option value="retail">
                    Retail
                  </option>

                  <option value="food">
                    Food Business
                  </option>

                  <option value="other">
                    Other
                  </option>
                </select>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>State</label>
                  <input
                    type="text"
                    name="state"
                    value={form.state}
                    onChange={handleChange}
                    placeholder="Enter state"
                    required
                  />
                </div>

                <div className="form-group">
                  <label>District</label>
                  <input
                    type="text"
                    name="district"
                    value={form.district}
                    onChange={handleChange}
                    placeholder="Enter district"
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Preferred Language</label>
                <select
                  name="preferred_language"
                  value={form.preferred_language}
                  onChange={handleChange}
                  required
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="te">Telugu</option>
                </select>
              </div>
            </>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading
              ? "Please wait..."
              : mode === "login"
              ? "Login"
              : "Create Account"}
          </button>

        </form>

        {/* Footer */}
        <div className="auth-footer">
          {mode === "login" ? (
            <p>
              Don't have an account?{" "}
              <button
                type="button"
                onClick={() => switchMode("register")}
              >
                Register here
              </button>
            </p>
          ) : (
            <p>
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => switchMode("login")}
              >
                Login here
              </button>
            </p>
          )}
        </div>

      </div>
    </div>
  );
}

export default AuthPage;
