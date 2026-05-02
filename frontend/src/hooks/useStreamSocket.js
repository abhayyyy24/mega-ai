import { useEffect, useRef, useState, useCallback } from "react";
import { API } from "../config/constants";
import { SocketStatus } from "./useIngestSocket";

export function useStreamSocket(sessionId) {
  const socketRef = useRef(null);
  const imgRef = useRef(null);
  const objectUrlRef = useRef(null);

  const [status, setStatus] = useState(SocketStatus.IDLE);
  const [error, setError] = useState(null);

  const revokeCurrentUrl = useCallback(() => {
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
  }, []);

  const disconnect = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.close(1000, "Client disconnected");
      socketRef.current = null;
    }
    revokeCurrentUrl();
    setStatus(SocketStatus.DISCONNECTED);
  }, [revokeCurrentUrl]);

  const connect = useCallback(() => {
    if (!sessionId) return;

    if (socketRef.current?.readyState === WebSocket.OPEN) return;

    setStatus(SocketStatus.CONNECTING);
    setError(null);

    const url = API.ws.stream(sessionId);
    const socket = new WebSocket(url);
    socket.binaryType = "blob";
    socketRef.current = socket;

    socket.onopen = () => {
      setStatus(SocketStatus.CONNECTED);
    };

    socket.onmessage = (event) => {
      if (!(event.data instanceof Blob)) return;

      // Revoke previous object URL to avoid memory leaks
      revokeCurrentUrl();

      const objectUrl = URL.createObjectURL(event.data);
      objectUrlRef.current = objectUrl;

      if (imgRef.current) {
        imgRef.current.src = objectUrl;
      }
    };

    socket.onerror = () => {
      setError("Stream WebSocket connection error.");
      setStatus(SocketStatus.ERROR);
    };

    socket.onclose = (event) => {
      revokeCurrentUrl();
      if (event.code !== 1000) {
        setStatus(SocketStatus.ERROR);
        setError(`Stream closed unexpectedly (code ${event.code})`);
      } else {
        setStatus(SocketStatus.DISCONNECTED);
      }
    };
  }, [sessionId, revokeCurrentUrl]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      disconnect();
    };
  }, [disconnect]);

  return {
    imgRef,
    status,
    error,
    connect,
    disconnect,
  };
}