export function KPICard({
  label,
  value,
  prefix = "",
  suffix = "",
  trend,
  trendLabel,
}) {
  const isPositive = trend > 0;
  const displayPrefix = prefix === "INR" ? "\u20B9" : prefix;
  return (
    <div className="kpi-card">
      <p className="kpi-label">{label}</p>
      <p className="kpi-value">
        {displayPrefix && <span className="kpi-prefix">{displayPrefix}</span>}
        {typeof value === "number" ? value.toLocaleString("en-IN") : value ?? "\u2014"}
        {suffix}
      </p>
      {trend !== undefined && (
        <p className={`kpi-trend ${isPositive ? "trend-up" : "trend-down"}`}>
          {isPositive ? "\u25B2" : "\u25BC"} {Math.abs(trend)}%{" "}
          {trendLabel || "vs last period"}
        </p>
      )}
    </div>
  );
}
