import { useState } from "react";

export function FilterBar({ onFilterChange }) {
  const [dateRange, setDateRange] = useState("30d");
  const [plan, setPlan] = useState("all");

  const handleDateChange = (e) => {
    setDateRange(e.target.value);
    onFilterChange?.({ dateRange: e.target.value, plan });
  };

  const handlePlanChange = (e) => {
    setPlan(e.target.value);
    onFilterChange?.({ dateRange, plan: e.target.value });
  };

  return (
    <div className="filter-bar">
      <div className="filter-group">
        <label htmlFor="date-range">Period</label>
        <select id="date-range" value={dateRange} onChange={handleDateChange}>
          <option value="7d">Last 7 days</option>
          <option value="30d">Last 30 days</option>
          <option value="90d">Last 90 days</option>
          <option value="6m">Last 6 months</option>
          <option value="12m">Last 12 months</option>
        </select>
      </div>
      <div className="filter-group">
        <label htmlFor="plan-filter">Plan</label>
        <select id="plan-filter" value={plan} onChange={handlePlanChange}>
          <option value="all">All Plans</option>
          <option value="free">Free</option>
          <option value="starter">Starter</option>
          <option value="pro">Pro</option>
          <option value="enterprise">Enterprise</option>
        </select>
      </div>
    </div>
  );
}
