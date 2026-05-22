import { useCallback, useMemo } from "react";
import { kpiApi } from "../api/kpiClient";
import { usePolling } from "../hooks/usePolling";

export function InsightCards() {
  const fetchInsights = useCallback(() => kpiApi.getInsights(), []);
  const { data } = usePolling(fetchInsights, 30000);
  const insights = useMemo(() => data?.insights || [], [data]);

  if (!insights.length) return null;

  return (
    <section className="insight-cards">
      {insights.map((text, i) => (
        <div key={i} className="insight-card">
          <span className="insight-icon">&#x1F4A1;</span>
          <p>{text}</p>
        </div>
      ))}
    </section>
  );
}
