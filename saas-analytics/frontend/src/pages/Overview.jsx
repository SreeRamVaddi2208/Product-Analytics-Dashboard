import { useCallback, useEffect, useMemo } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { KPICard } from "../components/KPICard";
import { LineChart } from "../components/LineChart";
import { ContentTable } from "../components/ContentTable";
import { PipelineStatus } from "../components/PipelineStatus";
import { InsightCards } from "../components/InsightCards";

export default function Overview({ onUpdate }) {
  const summaryFetch = useCallback(() => kpiApi.getOttSummary(), []);
  const wowFetch = useCallback(() => kpiApi.getOttSummaryWow(), []);
  const watchFetch = useCallback(() => kpiApi.getWatchTime(), []);
  const contentFetch = useCallback(() => kpiApi.getContentPerformance(), []);
  const sustainFetch = useCallback(() => kpiApi.getSustainability(), []);

  const { data: summary, lastUpdated } = usePolling(summaryFetch, 15000);
  const { data: wow } = usePolling(wowFetch, 60000);
  const { data: watchData } = usePolling(watchFetch, 60000);
  const { data: contentData } = usePolling(contentFetch, 60000);
  const { data: sustain } = usePolling(sustainFetch, 60000);

  useEffect(() => {
    if (lastUpdated && onUpdate) onUpdate(lastUpdated);
  }, [lastUpdated, onUpdate]);

  const watchChartData = useMemo(() => watchData?.data || [], [watchData]);
  const top5Content = useMemo(
    () => (contentData?.data || []).slice(0, 5),
    [contentData]
  );

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Overview</h1>
        <span className="last-updated">
          {lastUpdated
            ? `Updated ${lastUpdated.toLocaleTimeString()}`
            : "Loading..."}
        </span>
      </header>

      <InsightCards />

      <section className="kpi-grid">
        <KPICard
          label="Total Subscribers"
          value={summary?.total_subscribers}
          trend={wow?.subscribers_trend}
          trendLabel="vs last week"
        />
        <KPICard
          label="Daily Active Users"
          value={summary?.dau}
          trend={wow?.dau_trend}
          trendLabel="vs last week"
        />
        <KPICard
          label="Avg Watch Time"
          value={summary?.avg_watch_min}
          suffix=" min"
        />
        <KPICard
          label="Watch Hours (7d)"
          value={wow?.watch_hours_current}
          suffix=" hrs"
          trend={wow?.watch_hours_trend}
          trendLabel="vs last week"
        />
        <KPICard
          label="Weekly Revenue"
          value={wow?.revenue_current}
          prefix="INR"
          trend={wow?.revenue_trend}
          trendLabel="vs last week"
        />
      </section>

      {sustain && (
        <section className="green-impact">
          <h2 style={{ marginBottom: 8, color: "var(--accent)" }}>Green Impact (SD Default)</h2>
          <div className="kpi-grid">
            <KPICard label="GB Saved (30d)" value={sustain?.estimated_gb_saved} suffix=" GB" />
            <KPICard label="CO2 Avoided" value={sustain?.estimated_kg_co2_saved} suffix=" kg" />
            <KPICard label="Trees Equivalent" value={sustain?.trees_equivalent} />
          </div>
          <p className="green-disclaimer">{sustain?.disclaimer}</p>
        </section>
      )}

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Watch Hours Trend (30 days)</h2>
          <LineChart
            data={watchChartData}
            xKey="day"
            yKey="watch_hours"
            label="Watch Hours"
            fill
          />
        </div>
        <div className="chart-panel" style={{ padding: 0 }}>
          <ContentTable data={top5Content} />
        </div>
      </section>

      <section className="pipeline-section">
        <PipelineStatus />
      </section>
    </div>
  );
}
