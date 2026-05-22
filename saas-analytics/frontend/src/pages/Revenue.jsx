import { useCallback, useMemo } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { KPICard } from "../components/KPICard";
import { LineChart } from "../components/LineChart";
import { DonutChart } from "../components/DonutChart";
import { BarChart } from "../components/BarChart";
import { HorizontalBar } from "../components/HorizontalBar";

export default function Revenue() {
  const revenueFetch = useCallback(() => kpiApi.getOttRevenue(), []);
  const trendFetch = useCallback(() => kpiApi.getOttRevenueTrend(), []);
  const planRevFetch = useCallback(() => kpiApi.getOttPlanRevenue(), []);
  const churnFetch = useCallback(() => kpiApi.getOttChurn(), []);
  const planFetch = useCallback(() => kpiApi.getPlanDistribution(), []);
  const affordFetch = useCallback(() => kpiApi.getAffordability(), []);
  const planStateFetch = useCallback(() => kpiApi.getPlanByState(), []);

  const { data: revenue } = usePolling(revenueFetch, 15000);
  const { data: trendData } = usePolling(trendFetch, 60000);
  const { data: planRevData } = usePolling(planRevFetch, 60000);
  const { data: churn } = usePolling(churnFetch, 60000);
  const { data: planData } = usePolling(planFetch, 60000);
  const { data: affordData } = usePolling(affordFetch, 60000);
  const { data: planStateData } = usePolling(planStateFetch, 60000);

  const trendChartData = useMemo(() => trendData?.data || [], [trendData]);
  const planRevChartData = useMemo(() => planRevData?.data || [], [planRevData]);
  const planChartData = useMemo(() => planData?.data || [], [planData]);
  const affordRows = useMemo(() => affordData?.data || [], [affordData]);
  const planStateRows = useMemo(() => planStateData?.data || [], [planStateData]);

  const handleExport = () => {
    const token = localStorage.getItem("access_token");
    const base = process.env.REACT_APP_API_URL || "http://localhost:8000";
    window.open(`${base}/api/export/revenue-report?token=${token}`, "_blank");
  };

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Subscription Revenue</h1>
        <button className="export-btn" onClick={handleExport}>Export CSV</button>
      </header>

      <section className="kpi-grid">
        <KPICard label="Monthly Revenue (MRR)" value={revenue?.total_mrr} prefix="INR" />
        <KPICard label="Annual Revenue (ARR)" value={revenue?.total_arr} prefix="INR" />
        <KPICard label="ARPU (Paid)" value={revenue?.arpu} prefix="INR" />
        <KPICard label="Paid Subscribers" value={revenue?.paid_subscribers} />
        <KPICard label="Churn Rate" value={churn?.churn_rate_pct} suffix="%" />
        <KPICard label="Min per Rupee" value={affordData?.platform_min_per_rupee} suffix=" min/₹" />
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Monthly Revenue Trend (INR)</h2>
          <LineChart data={trendChartData} xKey="month" yKey="total_mrr" label="MRR (₹)" fill />
        </div>
        <div className="chart-panel">
          <h2>Revenue by Plan (INR / month)</h2>
          <BarChart data={planRevChartData} xKey="plan_name" yKey="monthly_revenue" label="Revenue (₹)" />
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>ARPU by State (INR)</h2>
          <HorizontalBar data={affordRows} labelKey="state" valueKey="arpu_inr" label="ARPU (₹)" />
        </div>
        <div className="chart-panel">
          <h2>Plan Distribution</h2>
          <DonutChart data={planChartData} labelKey="plan_name" valueKey="subscribers" />
        </div>
      </section>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Plan Pricing</h2>
          <div style={{ padding: "8px 0" }}>
            <table className="data-table">
              <thead>
                <tr><th>Plan</th><th>Subscribers</th><th>Price / month</th><th>Monthly Revenue</th></tr>
              </thead>
              <tbody>
                {planRevChartData.map((row, i) => (
                  <tr key={i}>
                    <td style={{ textTransform: "capitalize" }}>{row.plan_name}</td>
                    <td>{row.subscribers}</td>
                    <td>₹{row.price_per_month?.toLocaleString("en-IN")}</td>
                    <td>₹{row.monthly_revenue?.toLocaleString("en-IN")}</td>
                  </tr>
                ))}
                {planRevChartData.length > 0 && (
                  <tr style={{ fontWeight: 700, borderTop: "2px solid var(--border)" }}>
                    <td>Total</td>
                    <td>{planRevChartData.reduce((s, r) => s + (r.subscribers || 0), 0)}</td>
                    <td></td>
                    <td>₹{planRevChartData.reduce((s, r) => s + (r.monthly_revenue || 0), 0).toLocaleString("en-IN")}</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
        <div className="chart-panel">
          <h2>Plan x State (Top 10)</h2>
          <div style={{ padding: "8px 0", maxHeight: 300, overflowY: "auto" }}>
            <table className="data-table">
              <thead>
                <tr><th>State</th><th>Plan</th><th>Subscribers</th></tr>
              </thead>
              <tbody>
                {planStateRows.map((row, i) => (
                  <tr key={i}>
                    <td>{row.state}</td>
                    <td style={{ textTransform: "capitalize" }}>{row.plan_name}</td>
                    <td>{row.subscribers}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
