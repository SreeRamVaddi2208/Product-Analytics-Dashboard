import axios from "axios";

const client = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  timeout: 10000,
  headers: { "Content-Type": "application/json" },
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const kpiApi = {
  getPipelineStatus: () => client.get("/api/pipeline/status"),
  getPipelineHealth: () => client.get("/api/pipeline/health"),

  getOttSummary: () => client.get("/api/kpi/ott-summary"),
  getOttRevenue: () => client.get("/api/kpi/ott-revenue"),
  getOttRevenueTrend: () => client.get("/api/kpi/ott-revenue-trend"),
  getOttPlanRevenue: () => client.get("/api/kpi/ott-plan-revenue"),
  getOttChurn: () => client.get("/api/kpi/ott-churn"),
  getWatchTime: () => client.get("/api/kpi/watch-time"),
  getContentPerformance: () => client.get("/api/kpi/content-performance"),
  getGenreBreakdown: () => client.get("/api/kpi/genre-breakdown"),
  getLanguageSplit: () => client.get("/api/kpi/language-split"),
  getGeoDistribution: () => client.get("/api/kpi/geo-distribution"),
  getPlanDistribution: () => client.get("/api/kpi/plan-distribution"),
  getDeviceSplit: () => client.get("/api/kpi/device-split"),
  getInsights: () => client.get("/api/kpi/insights"),
  getLiveOps: () => client.get("/api/kpi/live-ops"),
  getLiveTopContent: () => client.get("/api/kpi/live-ops/top-content"),
  getRetention: () => client.get("/api/kpi/retention"),
  getContentPerformanceFiltered: (state) =>
    client.get(`/api/kpi/content-performance-filtered${state ? `?state=${state}` : ""}`),
  getGenreBreakdownFiltered: (state) =>
    client.get(`/api/kpi/genre-breakdown-filtered${state ? `?state=${state}` : ""}`),
  getLanguageSplitFiltered: (state) =>
    client.get(`/api/kpi/language-split-filtered${state ? `?state=${state}` : ""}`),
  getLanguagePreference: () => client.get("/api/kpi/language-preference"),
  getLanguageMatch: () => client.get("/api/kpi/language-match"),
  getCityDistribution: () => client.get("/api/kpi/city-distribution"),
  getSustainability: () => client.get("/api/kpi/sustainability"),
  getAffordability: () => client.get("/api/kpi/affordability"),
  getPlanByState: () => client.get("/api/kpi/plan-by-state"),
  getOttSummaryWow: () => client.get("/api/kpi/ott-summary-wow"),
  getMe: () => client.get("/api/auth/me"),
};

export default client;
