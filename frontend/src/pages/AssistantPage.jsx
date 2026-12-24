import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { MessageSquare, Trash2 } from "lucide-react";

import api from "../services/api";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import VoiceAssistant from "../components/VoiceAssistant";

function AssistantPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialParam = searchParams.get("conversation");
  const parsedInitial = initialParam ? Number(initialParam) : null;

  const [selectedId, setSelectedId] = useState(
    Number.isFinite(parsedInitial) && parsedInitial > 0 ? parsedInitial : null
  );
  const [assistantKey, setAssistantKey] = useState(0);
  const [conversations, setConversations] = useState([]);
  const [listLoading, setListLoading] = useState(true);

  const loadConversations = useCallback(() => {
    return api
      .get("assistant/conversations/")
      .then((res) => {
        const items = Array.isArray(res.data)
          ? res.data
          : res.data.results || [];
        setConversations(items);
      })
      .catch(() => {})
      .finally(() => setListLoading(false));
  }, []);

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
      })
      .catch(() => {})
      .finally(() => {
        if (active) setListLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleSelectConversation = (id) => {
    setSelectedId(id);
    setAssistantKey((k) => k + 1);
    if (id) {
      setSearchParams({ conversation: String(id) });
    } else {
      setSearchParams({});
    }
  };

  const handleConversationChange = useCallback(
    (newId) => {
      setSelectedId(newId);
      if (newId) {
        setSearchParams({ conversation: String(newId) });
      } else {
        setSearchParams({});
      }
      loadConversations();
    },
    [loadConversations, setSearchParams]
  );

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await api.delete(`assistant/conversations/${id}/`);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (selectedId === id) {
        handleSelectConversation(null);
      }
    } catch {
      // Ignore delete error gracefully
    }
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />

      <main className="dashboard-main">
        <Header title="AI Voice Assistant" />

        <div className="assistant-page-grid">
          <aside className="assistant-history-panel">
            <div className="assistant-history-header">
              <h3>Recent Conversations</h3>
              <button
                type="button"
                className="secondary-button"
                onClick={() => handleSelectConversation(null)}
              >
                + New
              </button>
            </div>

            {listLoading ? (
              <p className="dashboard-message">Loading history...</p>
            ) : conversations.length === 0 ? (
              <p className="dashboard-message">
                Your saved voice and text chats will appear here.
              </p>
            ) : (
              <div className="assistant-history-list">
                {conversations.map((conv) => (
                  <div
                    key={conv.id}
                    className={`history-item ${
                      selectedId === conv.id ? "active" : ""
                    }`}
                    onClick={() => handleSelectConversation(conv.id)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") handleSelectConversation(conv.id);
                    }}
                  >
                    <MessageSquare size={16} className="history-item-icon" />
                    <div className="history-item-text">
                      <strong>{conv.title}</strong>
                      <span>
                        {conv.language.toUpperCase()} · {conv.message_count || 0}{" "}
                        msgs
                      </span>
                    </div>
                    <button
                      type="button"
                      className="history-delete-btn"
                      onClick={(e) => handleDelete(e, conv.id)}
                      aria-label="Delete conversation"
                      title="Delete conversation"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </aside>

          <section className="assistant-main-panel">
            <VoiceAssistant
              key={assistantKey}
              initialConversationId={selectedId}
              onConversationChange={handleConversationChange}
            />
          </section>
        </div>
      </main>
    </div>
  );
}

export default AssistantPage;
