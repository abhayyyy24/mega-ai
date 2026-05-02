import { SocketStatus } from "../../hooks/useIngestSocket";
import "./StatusBar.css";

function StatusItem({ label, status }) {
  return (
    <div className={`status-bar__item status-bar__item--${status}`}>
      <div className="status-bar__dot" />
      <span className="status-bar__label">{label}</span>
    </div>
  );
}

export function StatusBar({ ingestStatus, streamStatus, sessionId }) {
  return (
    <header className="status-bar">
      <div className="status-bar__brand">
        MEGA<span>AI</span>
      </div>

      <div className="status-bar__divider" />

      <StatusItem label="Ingest" status={ingestStatus} />

      <div className="status-bar__divider" />

      <StatusItem label="Stream" status={streamStatus} />

      <div className="status-bar__divider" />

      <StatusItem
        label="DB"
        status={
          ingestStatus === SocketStatus.CONNECTED
            ? SocketStatus.CONNECTED
            : SocketStatus.DISCONNECTED
        }
      />

      {sessionId && (
        <div className="status-bar__session">
          SESSION&nbsp;<span>{sessionId.slice(0, 8).toUpperCase()}</span>
        </div>
      )}
    </header>
  );
}