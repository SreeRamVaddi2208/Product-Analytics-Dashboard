import { useCallback } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";

export function PipelineStatus() {
  const fetchHealth = useCallback(() => kpiApi.getPipelineHealth(), []);
  const { data, loading } = usePolling(fetchHealth, 15000);

  if (loading) return <div className="pipeline-status">Loading pipeline status...</div>;
  if (!data) return null;

  const sources = data.sources || {};

  return (
    <div className="pipeline-status">
      <h3>Pipeline Health</h3>
      <div className={`pipeline-badge ${data.healthy ? "badge-healthy" : "badge-unhealthy"}`}>
        {data.healthy ? "All Healthy" : "Issues Detected"}
      </div>
      <table className="pipeline-table">
        <thead>
          <tr>
            <th>Source</th>
            <th>Status</th>
            <th>Last Run</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(sources).map(([name, info]) => (
            <tr key={name}>
              <td>{name}</td>
              <td>
                <span className={`status-dot status-${info.status}`} />
                {info.status}
              </td>
              <td>
                {info.started_at
                  ? new Date(info.started_at).toLocaleTimeString()
                  : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
