import { useState, useEffect, useCallback } from "react";
import { useBandwidth } from "../contexts/BandwidthContext";

export function usePolling(fetchFn, intervalMs = 10000) {
  const { liteMode } = useBandwidth();
  const effectiveInterval = liteMode ? intervalMs * 2 : intervalMs;

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const doFetch = useCallback(async () => {
    try {
      const response = await fetchFn();
      setData(response.data);
      setError(null);
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message || "Fetch error");
    } finally {
      setLoading(false);
    }
  }, [fetchFn]);

  useEffect(() => {
    doFetch();
    const interval = setInterval(doFetch, effectiveInterval);
    return () => clearInterval(interval);
  }, [doFetch, effectiveInterval]);

  return { data, loading, error, lastUpdated, refetch: doFetch };
}
