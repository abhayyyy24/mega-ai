import { useState, useCallback, useMemo } from "react";
import { v4 as uuidv4 } from "uuid";
import { StatusBar } from "../components/StatusBar/StatusBar";
import { VideoPanel } from "../components/VideoPanel/VideoPanel";
import { ROIPanel } from "../components/ROIPanel/ROIPanel";
import { SessionPicker } from "../components/SessionPicker/SessionPicker";
import { useROIData } from "../hooks/useROIData";
import { SocketStatus } from "../hooks/useIngestSocket";
import "./Dashboard.css";

// Generate a stable session ID for this browser tab's lifetime
function createSessionId() {
  return uuidv4();
}

export function Dashboard() {
  const [sessionId] = useState(createSessionId);
  const [isStreaming, setIsStreaming] = useState(false);
  const [lastDetection, setLastDetection] = useState(null);
  const [ingestStatus, setIngestStatus] = useState(SocketStatus.IDLE);
  const [streamStatus, setStreamStatus] = useState(SocketStatus.IDLE);

  const {
    records,
    total,
    page,
    loading: roiLoading,
    error: roiError,
    goToPage,
  } = useROIData(sessionId, isStreaming);

  const handleDetection = useCallback((detection) => {
    setLastDetection(detection);
  }, []);

  const handleStreamingChange = useCallback((streaming) => {
    setIsStreaming(streaming);
    if (!streaming) setLastDetection(null);
  }, []);

  return (
    <div className="dashboard">
      <StatusBar
        ingestStatus={ingestStatus}
        streamStatus={streamStatus}
        sessionId={sessionId}
      />

      <main className="dashboard__main">
        <div className="dashboard__left">
          <VideoPanel
            sessionId={sessionId}
            onDetection={handleDetection}
            isStreaming={isStreaming}
            onStreamingChange={handleStreamingChange}
            onIngestStatusChange={setIngestStatus}
            onStreamStatusChange={setStreamStatus}
          />
          <SessionPicker activeSessionId={sessionId} />
        </div>

        <ROIPanel
          detection={lastDetection}
          records={records}
          total={total}
          page={page}
          loading={roiLoading}
          error={roiError}
          goToPage={goToPage}
        />
      </main>
    </div>
  );
}