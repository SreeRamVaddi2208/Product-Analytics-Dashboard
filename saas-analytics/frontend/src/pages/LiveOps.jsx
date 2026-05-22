import { useCallback, useMemo, useState, useEffect, useRef } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { KPICard } from "../components/KPICard";
import { BarChart } from "../components/BarChart";
import { useBandwidth } from "../contexts/BandwidthContext";

export default function LiveOps() {
  const [sseData, setSseData] = useState({});
  const eventSourceRef = useRef(null);
  const { liteMode } = useBandwidth();

  useEffect(() => {
    if (liteMode) {
      if (eventSourceRef.current) eventSourceRef.current.close();
      return;
    }
    const baseUrl = process.env.REACT_APP_API_URL || "http://localhost:8000";
    const es = new EventSource(`${baseUrl}/api/stream/live-ops`);
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data);
        if (!parsed.error) setSseData(parsed);
      } catch { /* ignore parse errors */ }
    };

    es.onerror = () => {
      es.close();
      setTimeout(() => {
        const retry = new EventSource(`${baseUrl}/api/stream/live-ops`);
        eventSourceRef.current = retry;
        retry.onmessage = es.onmessage;
        retry.onerror = es.onerror;
      }, 5000);
    };

    return () => {
      if (eventSourceRef.current) eventSourceRef.current.close();
    };
  }, [liteMode]);

  const opsFetch = useCallback(() => kpiApi.getLiveOps(), []);
  const topFetch = useCallback(() => kpiApi.getLiveTopContent(), []);

  const { data: ops } = usePolling(opsFetch, 15000);
  const { data: topData } = usePolling(topFetch, 15000);

  const topContent = useMemo(() => topData?.data || [], [topData]);

  const concurrent = sseData.concurrent_viewers ?? ops?.concurrent_viewers;
  const lastHour = sseData.viewers_last_hour ?? ops?.viewers_last_hour;
  const hoursToday = sseData.watch_hours_today ?? ops?.watch_hours_today;

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Live Ops</h1>
        <span className="live-pulse" />
        {sseData.concurrent_viewers !== undefined && (
          <span style={{ fontSize: 11, color: "var(--accent)", marginLeft: 8 }}>LIVE</span>
        )}
      </header>

      <section className="kpi-grid">
        <KPICard label="Concurrent Viewers" value={concurrent} />
        <KPICard label="Viewers (last hour)" value={lastHour} />
        <KPICard label="Watch Hours Today" value={hoursToday} suffix=" hrs" />
        <KPICard label="Live Watch Hours (7d)" value={ops?.live_watch_hours_7d} suffix=" hrs" />
        <KPICard label="VOD Watch Hours (7d)" value={ops?.vod_watch_hours_7d} suffix=" hrs" />
        <KPICard label="Live Completion" value={ops?.live_completion_pct} suffix="%" />
        <KPICard label="VOD Completion" value={ops?.vod_completion_pct} suffix="%" />
      </section>

      <section className="charts-grid">
        <div className="chart-panel" style={{ gridColumn: "1 / -1" }}>
          <h2>Top Content Right Now (last 2h)</h2>
          {topContent.length > 0 ? (
            <BarChart
              data={topContent}
              xKey="title"
              yKey="active_viewers"
              label="Active Viewers"
            />
          ) : (
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>No active viewers in the last 2 hours.</p>
          )}
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Currently Watching</h2>
          <table className="data-table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Type</th>
                <th>Genre</th>
                <th>Viewers</th>
                <th>Hours</th>
              </tr>
            </thead>
            <tbody>
              {topContent.map((row, i) => (
                <tr key={i}>
                  <td>{row.title}</td>
                  <td style={{ textTransform: "capitalize" }}>{row.content_type}</td>
                  <td>{row.genre}</td>
                  <td>{row.active_viewers}</td>
                  <td>{row.watch_hours}</td>
                </tr>
              ))}
              {topContent.length === 0 && (
                <tr><td colSpan={5} style={{ textAlign: "center", color: "var(--text-secondary)" }}>No data</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
