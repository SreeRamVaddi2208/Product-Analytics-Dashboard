import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { DonutChart } from "../components/DonutChart";
import { BarChart } from "../components/BarChart";
import { ContentTable } from "../components/ContentTable";

export default function Content() {
  const [searchParams, setSearchParams] = useSearchParams();
  const stateFilter = searchParams.get("state");

  const genreFetch = useCallback(
    () => stateFilter ? kpiApi.getGenreBreakdownFiltered(stateFilter) : kpiApi.getGenreBreakdown(),
    [stateFilter]
  );
  const langFetch = useCallback(
    () => stateFilter ? kpiApi.getLanguageSplitFiltered(stateFilter) : kpiApi.getLanguageSplit(),
    [stateFilter]
  );
  const contentFetch = useCallback(
    () => stateFilter ? kpiApi.getContentPerformanceFiltered(stateFilter) : kpiApi.getContentPerformance(),
    [stateFilter]
  );

  const { data: genreData } = usePolling(genreFetch, 60000);
  const { data: langData } = usePolling(langFetch, 60000);
  const { data: contentData } = usePolling(contentFetch, 60000);

  const genreChartData = useMemo(() => genreData?.data || [], [genreData]);
  const langChartData = useMemo(() => langData?.data || [], [langData]);
  const tableData = useMemo(() => contentData?.data || [], [contentData]);

  const clearFilter = () => setSearchParams({});

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Content Analytics</h1>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {stateFilter && (
            <div className="state-filter-badge">
              Filtered: <strong>{stateFilter}</strong>
              <button onClick={clearFilter} className="clear-filter-btn">✕ Clear</button>
            </div>
          )}
          <button className="export-btn" onClick={() => {
            const token = localStorage.getItem("access_token");
            const base = process.env.REACT_APP_API_URL || "http://localhost:8000";
            window.open(`${base}/api/export/content-report?token=${token}`, "_blank");
          }}>Export CSV</button>
        </div>
      </header>

      <section className="charts-grid">
        <div className="chart-panel">
          <h2>Watch Hours by Genre{stateFilter ? ` (${stateFilter})` : ""}</h2>
          <DonutChart
            data={genreChartData}
            labelKey="genre"
            valueKey="watch_hours"
          />
        </div>
        <div className="chart-panel">
          <h2>Watch Hours by Language{stateFilter ? ` (${stateFilter})` : ""}</h2>
          <BarChart
            data={langChartData}
            xKey="language"
            yKey="watch_hours"
            label="Watch Hours"
          />
        </div>
      </section>

      <section style={{ marginTop: 0 }}>
        <ContentTable data={tableData} />
      </section>
    </div>
  );
}
