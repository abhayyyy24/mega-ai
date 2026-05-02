import { useState, useEffect, useCallback, useRef } from "react";
import { API, ROI } from "../config/constants";

export function useROIData(sessionId, enabled = false) {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  const fetchROI = useCallback(
    async (pageNum = 1) => {
      if (!sessionId) return;

      setLoading(true);
      setError(null);

      try {
        const url = new URL(API.http.roi);
        url.searchParams.set("session_id", sessionId);
        url.searchParams.set("page", pageNum);
        url.searchParams.set("page_size", ROI.defaultPageSize);

        const response = await fetch(url.toString());

        if (response.status === 404) {
          // No records yet — not an error, just empty
          setRecords([]);
          setTotal(0);
          return;
        }

        if (!response.ok) {
          throw new Error(`Server error: ${response.status}`);
        }

        const data = await response.json();
        setRecords(data.records);
        setTotal(data.total);
        setPage(data.page);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [sessionId]
  );

  const startPolling = useCallback(() => {
    if (pollRef.current) return;

    fetchROI(1);

    pollRef.current = setInterval(() => {
      fetchROI(1);
    }, ROI.pollInterval);
  }, [fetchROI]);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const goToPage = useCallback(
    (pageNum) => {
      fetchROI(pageNum);
    },
    [fetchROI]
  );

  // Start or stop polling based on enabled flag
  useEffect(() => {
    if (enabled && sessionId) {
      startPolling();
    } else {
      stopPolling();
    }

    return () => {
      stopPolling();
    };
  }, [enabled, sessionId, startPolling, stopPolling]);

  return {
    records,
    total,
    page,
    loading,
    error,
    goToPage,
    refresh: () => fetchROI(page),
  };
}