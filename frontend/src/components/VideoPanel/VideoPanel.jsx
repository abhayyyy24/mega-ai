import { useEffect } from "react";
import { useWebcam } from "../../hooks/useWebcam";
import { useIngestSocket, SocketStatus } from "../../hooks/useIngestSocket";
import { useStreamSocket } from "../../hooks/useStreamSocket";
import "./VideoPanel.css";

export function VideoPanel({ sessionId, onDetection, isStreaming, onStreamingChange,onIngestStatusChange,onStreamStatusChange }) {
  const {
    videoRef,
    isReady: webcamReady,
    error: webcamError,
    start: startWebcam,
    stop: stopWebcam,
    captureFrame,
  } = useWebcam();

  const {
    status: ingestStatus,
    lastDetection,
    connect: connectIngest,
    disconnect: disconnectIngest,
  } = useIngestSocket(sessionId, captureFrame);

  const {
    imgRef,
    status: streamStatus,
    connect: connectStream,
    disconnect: disconnectStream,
  } = useStreamSocket(sessionId);

  // Propagate detection results up to Dashboard
  useEffect(() => {
    if (lastDetection) onDetection(lastDetection);
  }, [lastDetection, onDetection]);

  const handleStart = async () => {
    await startWebcam();
    setTimeout(() => {
    connectIngest();
    connectStream();
  }, 500);
  onStreamingChange(true);
  };

  const handleStop = () => {
    disconnectIngest();
    disconnectStream();
    stopWebcam();
    onStreamingChange(false);
  };

  useEffect(() => {
  onIngestStatusChange?.(ingestStatus);
}, [ingestStatus, onIngestStatusChange]);

useEffect(() => {
  onStreamStatusChange?.(streamStatus);
}, [streamStatus, onStreamStatusChange]);

  const isConnected = ingestStatus === SocketStatus.CONNECTED;
  const isConnecting = ingestStatus === SocketStatus.CONNECTING;

  return (
    <div className="video-panel">
      <div className="video-panel__screens">

        {/* Left — raw webcam feed */}
        <div className={`video-panel__screen ${!webcamReady ? "video-panel__screen--inactive" : ""}`}>
          <span className="video-panel__screen-label">RAW INPUT</span>

          {webcamReady && <div className="video-panel__scan" />}

          <video
            ref={videoRef}
            className="video-panel__video"
            muted
            playsInline
            style={{ display: webcamReady ? "block" : "none" }}
          />

          {!webcamReady && !webcamError && (
            <div className="video-panel__placeholder">
              <div className="video-panel__placeholder-icon">⬡</div>
              <span className="video-panel__placeholder-text">No Signal</span>
            </div>
          )}

          {webcamError && (
            <div className="video-panel__error-overlay">
              <span className="video-panel__error-code">Camera Error</span>
              <span className="video-panel__error-msg">{webcamError}</span>
            </div>
          )}
        </div>

        {/* Right — processed stream with bounding box */}
        <div className={`video-panel__screen video-panel__screen--processed ${!isConnected ? "video-panel__screen--inactive" : ""}`}>
          <span className="video-panel__screen-label">PROCESSED</span>

          {isConnected && <div className="video-panel__scan" />}

          <img
            ref={imgRef}
            className="video-panel__stream-img"
            alt="Processed stream"
            style={{ display: isConnected ? "block" : "none" }}
          />

          {!isConnected && (
            <div className="video-panel__placeholder">
              <div className="video-panel__placeholder-icon">⬡</div>
              <span className="video-panel__placeholder-text">
                {isConnecting ? "Connecting..." : "Awaiting Feed"}
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Controls */}
      <div className="video-panel__controls">
        {!isStreaming ? (
          <button
            className="video-panel__btn video-panel__btn--start"
            onClick={handleStart}
            disabled={isConnecting}
          >
            {isConnecting ? "Connecting..." : "Start Stream"}
          </button>
        ) : (
          <button
            className="video-panel__btn video-panel__btn--stop"
            onClick={handleStop}
          >
            Stop Stream
          </button>
        )}

        <div className="video-panel__stats">
          <div className="video-panel__stat">
            <span className="video-panel__stat-key">Ingest</span>
            <span className={`video-panel__stat-val ${isConnected ? "video-panel__stat-val--active" : ""}`}>
              {ingestStatus.toUpperCase()}
            </span>
          </div>
          <div className="video-panel__stat">
            <span className="video-panel__stat-key">Stream</span>
            <span className={`video-panel__stat-val ${streamStatus === SocketStatus.CONNECTED ? "video-panel__stat-val--active" : ""}`}>
              {streamStatus.toUpperCase()}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}