import { useState } from "react";
import { CheckCircle2, ArrowRight } from "lucide-react";

import api from "../services/api";

export default function ProgressiveProfilePrompt({
  nextQuestion,
  completionPercentage,
  onSaved,
}) {
  const [value, setValue] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  if (!nextQuestion || completionPercentage >= 100) {
    return (
      <div className="progressive-card complete">
        <CheckCircle2 size={22} className="progressive-complete-icon" />
        <div>
          <h3>Your business profile is complete</h3>
          <p>
            Vyapaar Sahayak has the details needed to personalize recommendations
            and eligibility checks.
          </p>
        </div>
      </div>
    );
  }

  const handleSave = async (e) => {
    e.preventDefault();
    if (value === "" || value === null || value === undefined) {
      setError("Please provide an answer to continue.");
      return;
    }

    setSaving(true);
    setError("");

    try {
      const payload = {};
      if (nextQuestion.input_type === "number") {
        payload[nextQuestion.field] = Number(value);
      } else {
        payload[nextQuestion.field] = String(value).trim();
      }

      const res = await api.patch("accounts/profile/", payload);
      setValue("");
      onSaved?.(res.data);
    } catch (err) {
      const data = err.response?.data;
      const firstErr =
        data && typeof data === "object" ? Object.values(data).flat()[0] : null;
      setError(
        typeof firstErr === "string"
          ? firstErr
          : "Could not save your answer. Please try again."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className="progressive-card" onSubmit={handleSave}>
      <div className="progressive-meta">
        <span>Quick Profile Step · {completionPercentage}% complete</span>
      </div>
      <h3>{nextQuestion.question}</h3>

      <div className="progressive-controls">
        {nextQuestion.input_type === "select" ? (
          <select
            value={value}
            onChange={(e) => setValue(e.target.value)}
            required
          >
            <option value="">Select an option...</option>
            {(nextQuestion.options || []).map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        ) : (
          <input
            type={nextQuestion.input_type || "text"}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder={nextQuestion.placeholder || nextQuestion.label}
            min={nextQuestion.input_type === "number" ? 0 : undefined}
            step={nextQuestion.field === "approximate_investment" ? "0.01" : undefined}
            required
          />
        )}

        <button type="submit" className="voice-start-button" disabled={saving}>
          {saving ? "Saving..." : "Save & Next"} <ArrowRight size={15} />
        </button>
      </div>

      {error && <p className="progressive-error">{error}</p>}
    </form>
  );
}
