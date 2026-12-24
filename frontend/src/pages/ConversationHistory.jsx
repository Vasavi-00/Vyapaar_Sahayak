import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MessageSquare, Trash2, ArrowRight, RefreshCw } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

const LANGUAGE_NAMES = {
  en: "English",
  hi: "Hindi",
  te: "Telugu",
};

function ConversationHistory() {
  const navigate = useNavigate();
  const [conversations, setConversations] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .get("assistant/conversations/")
      .then((res) => {
        if (!active) return;
        const items = Array.isArray(res.data)
          ? res.data
          : res.data.results || [];
        setConversations(items);
        setError("");
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err.response?.data?.error || "Unable to load conversation history."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const reload = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("assistant/conversations/");
      const items = Array.isArray(res.data)
        ? res.data
        : res.data.results || [];
      setConversations(items);
    } catch (err) {
      setError(
        err.response?.data?.error || "Unable to load conversation history."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`assistant/conversations/${id}/`);
      setConversations((prev) => prev.filter((c) => c.id !== id));
    } catch {
      setError("Could not delete conversation. Please try again.");
    }
  };

  const filtered = conversations.filter((c) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      c.title.toLowerCase().includes(q) ||
      (c.last_message?.content || "").toLowerCase().includes(q)
    );
  });

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="Conversation History" />

        <div className="dashboard-section">
          <div className="section-heading">
            <div>
              <h2>Saved Guidance Conversations</h2>
              <p>Resume any previous voice or text session with full context.</p>
            </div>
            <button
              type="button"
              className="secondary-button"
              onClick={() => navigate("/assistant")}
            >
              Open AI Assistant <ArrowRight size={16} />
            </button>
          </div>

          <input
            type="search"
            className="history-search-input"
            placeholder="Search conversations..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          {loading ? (
            <p className="dashboard-message">Loading conversations...</p>
          ) : error ? (
            <div className="dashboard-error">
              <p>{error}</p>
              <button type="button" className="secondary-button" onClick={reload}>
                <RefreshCw size={16} /> Retry
              </button>
            </div>
          ) : filtered.length === 0 ? (
            <div className="empty-state">
              <h3>No conversations found</h3>
              <p>Start a voice or text chat in the AI Assistant to save your guidance.</p>
            </div>
          ) : (
            <div className="history-cards-grid">
              {filtered.map((conv) => (
                <div className="service-card" key={conv.id}>
                  <div className="service-card-top">
                    <span className="service-icon blue">
                      <MessageSquare size={20} />
                    </span>
                    <span className="service-status available">
                      {LANGUAGE_NAMES[conv.language] || conv.language}
                    </span>
                  </div>
                  <h3>{conv.title}</h3>
                  <p>
                    {conv.last_message?.content || "No messages yet."}
                  </p>
                  <span className="history-card-meta">
                    {conv.message_count || 0} messages · Updated{" "}
                    {new Date(conv.updated_at).toLocaleDateString()}
                  </span>
                  <div className="history-card-actions">
                    <button
                      type="button"
                      className="service-link"
                      onClick={() =>
                        navigate(`/assistant?conversation=${conv.id}`)
                      }
                    >
                      Resume Chat <ArrowRight size={15} />
                    </button>
                    <button
                      type="button"
                      className="history-delete-btn"
                      onClick={() => handleDelete(conv.id)}
                      aria-label="Delete conversation"
                      title="Delete conversation"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default ConversationHistory;
