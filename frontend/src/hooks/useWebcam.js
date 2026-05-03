import { useEffect, useRef, useState, useCallback } from "react";
import { STREAM } from "../config/constants";

const DEFAULT_CONSTRAINTS = {
  video: {
    width: { ideal: STREAM.videoWidth },
    height: { ideal: STREAM.videoHeight },
    frameRate: { ideal: STREAM.frameRate },
    facingMode: "user",
  },
  audio: false,
};

export function useWebcam() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [isReady, setIsReady] = useState(false);
  const [error, setError] = useState(null);

  const start = useCallback(async () => {
    setError(null);

    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Camera access is not supported in this browser.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia(DEFAULT_CONSTRAINTS);
      streamRef.current = stream;

      await new Promise((resolve) => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.onloadedmetadata = () => {
            videoRef.current.play().then(() => {
              setIsReady(true);
              resolve();
            });
          };
        } else {
          resolve();
        }
      });

    } catch (err) {
      if (err.name === "NotAllowedError") {
        setError("Camera permission denied. Please allow camera access.");
      } else if (err.name === "NotFoundError") {
        setError("No camera found on this device.");
      } else if (err.name === "NotReadableError") {
        setError("Camera is already in use by another application.");
      } else {
        setError(`Camera error: ${err.message}`);
      }
      setIsReady(false);
    }
  }, []);

  const stop = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsReady(false);
    setError(null);
  }, []);

  const captureFrame = useCallback(() => {
  const video = videoRef.current;
  if (!video || video.readyState < 2 || video.videoWidth === 0) return null;

  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth || STREAM.videoWidth;
  canvas.height = video.videoHeight || STREAM.videoHeight;

  const ctx = canvas.getContext("2d");
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas;
}, []);

  useEffect(() => {
    return () => {
      stop();
    };
  }, [stop]);

  return {
    videoRef,
    isReady,
    error,
    start,
    stop,
    captureFrame,
  };
}