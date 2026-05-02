import { useState, useEffect, useCallback } from "react";
import { API } from "../../config/constants";
import "./SessionPicker.css";

export function SessionPicker({ activeSessionId }) {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [collapsed, setCollapsed] = useState(false);

  const fetchSessions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(API.http.sessions);
      if (!response.ok) throw new Error(`Server error: ${response.status}`);
      const data = await response.json();
      setSessions(data.sessions || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  // Fetch on mount and whenever active session changes
  useEffect(() => {
    fetchSessions();
  }, [activeSessionId, fetchSessions]);

  return (
    <div className={`session-picker ${collapsed ? "session-picker--collapsed" : ""}`}>
      <div
        className="session-picker__header"
        onClick={() => setCollapsed((c) => !c)}
      >
        <span className="session-picker__title">
          Past Sessions ({sessions.length})
        </span>
        <span className="session-picker__toggle">
          {collapsed ? "EXPAND" : "COLLAPSE"}
        </span>
      </div>

      {!collapsed && (
        <div className="session-picker__body">
          {loading && (
            <div className="session-picker__loading">SCANNING...</div>
          )}

          {error && (
            <div className="session-picker__error">ERR: {error}</div>
          )}

          {!loading && !error && sessions.length === 0 && (
            <div className="session-picker__empty">
              no previous sessions found
            </div>
          )}

          {!loading && !error && sessions.length > 0 && (
            <div className="session-picker__list">
              {sessions.map((sessionId) => {
                const isActive = sessionId === activeSessionId;
                return (
                  <div
                    key={sessionId}
                    className={`session-picker__item ${isActive ? "session-picker__item--active" : ""}`}
                  >
                    <div className="session-picker__item-dot" />
                    <span className="session-picker__item-id">
                      {sessionId.slice(0, 8).toUpperCase()}
                      <span style={{ opacity: 0.4 }}>
                        ...{sessionId.slice(-4).toUpperCase()}
                      </span>
                    </span>
                    {isActive && (
                      <span className="session-picker__item-badge">
                        ACTIVE
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}