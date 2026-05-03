import { useEffect, useRef, useState, useCallback } from "react";
import { API, STREAM } from "../config/constants";

export const SocketStatus = {
  IDLE: "idle",
  CONNECTING: "connecting",
  CONNECTED: "connected",
  DISCONNECTED: "disconnected",
  ERROR: "error",
};

export function useIngestSocket(sessionId, captureFrame) {
  const socketRef = useRef(null);
  const intervalRef = useRef(null);

  const [status, setStatus] = useState(SocketStatus.IDLE);
  const [lastDetection, setLastDetection] = useState(null);
  const [error, setError] = useState(null);

  const stopSending = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const disconnect = useCallback(() => {
    stopSending();

    if (socketRef.current) {
      socketRef.current.close(1000, "Client disconnected");
      socketRef.current = null;
    }

    setStatus(SocketStatus.DISCONNECTED);
  }, [stopSending]);

  const startSending = useCallback(() => {
  stopSending();

  // Small delay to ensure webcam is ready before sending frames
  setTimeout(() => {
    intervalRef.current = setInterval(() => {
      const socket = socketRef.current;

      if (!socket || socket.readyState !== WebSocket.OPEN) return;

      const canvas = captureFrame();
      if (!canvas) return;

      canvas.toBlob(
        (blob) => {
          if (!blob) return;
          blob.arrayBuffer().then((buffer) => {
            if (socketRef.current?.readyState === WebSocket.OPEN) {
              socketRef.current.send(buffer);
            }
          });
        },
        "image/jpeg",
        STREAM.jpegQuality
      );
    }, STREAM.frameInterval);
  }, 1000);
}, [captureFrame, stopSending]);

  const connect = useCallback(() => {
    if (!sessionId) return;

    if (socketRef.current?.readyState === WebSocket.OPEN) return;

    setStatus(SocketStatus.CONNECTING);
    setError(null);

    const url = API.ws.ingest(sessionId);
    const socket = new WebSocket(url);
    socket.binaryType = "arraybuffer";
    socketRef.current = socket;

    socket.onopen = () => {
      setStatus(SocketStatus.CONNECTED);
      startSending();
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setLastDetection(data);
      } catch {
        // non-JSON message, ignore
      }
    };

    socket.onerror = () => {
      setError("Ingest WebSocket connection error.");
      setStatus(SocketStatus.ERROR);
    };

    socket.onclose = (event) => {
      stopSending();
      if (event.code !== 1000) {
        setStatus(SocketStatus.ERROR);
        setError(`Connection closed unexpectedly (code ${event.code})`);
      } else {
        setStatus(SocketStatus.DISCONNECTED);
      }
    };
  }, [sessionId, startSending, stopSending]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    status,
    lastDetection,
    error,
    connect,
    disconnect,
  };
}