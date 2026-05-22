import { useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { HorizontalBar } from "../components/HorizontalBar";
import { DonutChart } from "../components/DonutChart";
import { BarChart } from "../components/BarChart";
import { KPICard } from "../components/KPICard";

export default function Audience() {
  const navigate = useNavigate();

  const geoFetch = useCallback(() => kpiApi.getGeoDistribution(), []);
  const planFetch = useCallback(() => kpiApi.getPlanDistribution(), []);
  const deviceFetch = useCallback(() => kpiApi.getDeviceSplit(), []);
  const summaryFetch = useCallback(() => kpiApi.getOttSummary(), []);
  const retentionFetch = useCallback(() => kpiApi.getRetention(), []);
  const langPrefFetch = useCallback(() => kpiApi.getLanguagePreference(), []);
  const cityFetch = useCallback(() => kpiApi.getCityDistribution(), []);

  const { data: geoData } = usePolling(geoFetch, 60000);
  const { data: planData } = usePolling(planFetch, 60000);
  const { data: deviceData } = usePolling(deviceFetch, 60000);
  const { data: summary } = usePolling(summaryFetch, 15000);
  const { data: retentionData } = usePolling(retentionFetch, 60000);
  const { data: langPrefData } = usePolling(langPrefFetch, 60000);
  const { data: cityData } = usePolling(cityFetch, 60000);

  const geoChartData = useMemo(() => geoData?.data || [], [geoData]);
  const planChartData = useMemo(() => planData?.data || [], [planData]);
  const deviceChartData = useMemo(() => deviceData?.data || [], [deviceData]);
  const retentionRows = useMemo(() => retentionData?.data || [], [retentionData]);
  const langPrefs = useMemo(() => langPrefData?.preferences || [], [langPrefData]);
  const cityChartData = useMemo(() => cityData?.data || [], [cityData]);

  const handleStateClick = (state) => {
    if (state) navigate(`/content?state=${encodeURIComponent(state)}`);
  };

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Audience Insights</h1>
      </header>

      <section className="kpi-grid">
        <KPICard label="Total Subscribers" value={summary?.total_subscribers} />
        <KPICard label="Daily Active Users" value={summary?.dau} />
        <KPICard
          label="Watching in Preferred Language"
          value={langPrefData?.match_rate_pct}
          suffix="%"
        />
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Subscribers by State (Top 10) <span style={{fontSize:11,color:"var(--text-secondary)",fontWeight:400}}>— click to drill down</span></h2>
          <HorizontalBar
            data={geoChartData}
            labelKey="state"
            valueKey="subscribers"
            label="Subscribers"
            onClick={handleStateClick}
          />
        </div>
        <div className="chart-panel">
          <h2>Top Cities</h2>
          <HorizontalBar
            data={cityChartData}
            labelKey="city"
            valueKey="subscribers"
            label="Subscribers"
          />
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Language Preference</h2>
          <HorizontalBar
            data={langPrefs}
            labelKey="language_pref"
            valueKey="subscribers"
            label="Subscribers"
          />
        </div>
        <div className="chart-panel">
          <h2>Plan Distribution</h2>
          <DonutChart
            data={planChartData}
            labelKey="plan_name"
            valueKey="subscribers"
          />
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Watch Hours by Device</h2>
          <BarChart
            data={deviceChartData}
            xKey="device"
            yKey="watch_hours"
            label="Watch Hours"
          />
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel" style={{ gridColumn: "1 / -1" }}>
          <h2>Cohort Retention</h2>
          <table className="data-table">
            <thead>
              <tr>
                <th>Cohort Month</th>
                <th>Size</th>
                <th>Day 7</th>
                <th>Day 30</th>
                <th>D7 %</th>
                <th>D30 %</th>
              </tr>
            </thead>
            <tbody>
              {retentionRows.map((row, i) => (
                <tr key={i}>
                  <td>{new Date(row.cohort_month).toLocaleDateString("en-IN", { year: "numeric", month: "short" })}</td>
                  <td>{row.cohort_size}</td>
                  <td>{row.retained_d7}</td>
                  <td>{row.retained_d30}</td>
                  <td>{row.retention_d7_pct}%</td>
                  <td>{row.retention_d30_pct}%</td>
                </tr>
              ))}
              {retentionRows.length === 0 && (
                <tr><td colSpan={6} style={{ textAlign: "center", color: "var(--text-secondary)" }}>Loading...</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
