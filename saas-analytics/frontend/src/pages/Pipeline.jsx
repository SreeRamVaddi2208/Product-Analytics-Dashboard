import { useCallback } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";
import { PipelineStatus } from "../components/PipelineStatus";

export default function Pipeline() {
  const statusFetch = useCallback(() => kpiApi.getPipelineStatus(), []);
  const { data, loading, lastUpdated } = usePolling(statusFetch, 10000);

  const runs = data?.data || [];

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Pipeline</h1>
        <span className="last-updated">
          {lastUpdated
            ? `Updated ${lastUpdated.toLocaleTimeString()}`
            : "Loading..."}
        </span>
      </header>

      <PipelineStatus />

      <section className="table-section">
        <h2>Recent Runs</h2>
        {loading ? (
          <p>Loading...</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Source</th>
                <th>Status</th>
                <th>Extracted</th>
                <th>Loaded</th>
                <th>Started</th>
                <th>Completed</th>
                <th>Error</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run, i) => (
                <tr key={run.run_id || i}>
                  <td>{run.source_name}</td>
                  <td>
                    <span className={`status-dot status-${run.status}`} />
                    {run.status}
                  </td>
                  <td>{run.rows_extracted}</td>
                  <td>{run.rows_loaded}</td>
                  <td>
                    {run.started_at
                      ? new Date(run.started_at).toLocaleString()
                      : "—"}
                  </td>
                  <td>
                    {run.completed_at
                      ? new Date(run.completed_at).toLocaleString()
                      : "—"}
                  </td>
                  <td className="error-cell">
                    {run.error_message || "—"}
                  </td>
                </tr>
              ))}
              {runs.length === 0 && (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center" }}>
                    No pipeline runs recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
