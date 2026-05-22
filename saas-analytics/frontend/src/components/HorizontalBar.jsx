import { Bar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";
import { useBandwidth } from "../contexts/BandwidthContext";

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const COLORS = [
  "rgba(0,200,83,0.8)",
  "rgba(0,137,123,0.8)",
  "rgba(0,200,83,0.6)",
  "rgba(0,137,123,0.6)",
  "rgba(0,200,83,0.45)",
  "rgba(0,137,123,0.45)",
  "rgba(0,200,83,0.35)",
  "rgba(0,137,123,0.35)",
  "rgba(0,200,83,0.25)",
  "rgba(0,137,123,0.25)",
];

export function HorizontalBar({ data = [], labelKey, valueKey, label = "", onClick }) {
  const { liteMode } = useBandwidth();
  const labels = data.map((d) => d[labelKey] || "");
  const chartData = {
    labels,
    datasets: [
      {
        label: label || valueKey,
        data: data.map((d) => d[valueKey]),
        backgroundColor: COLORS.slice(0, data.length),
        borderRadius: 4,
        barThickness: 22,
      },
    ],
  };

  const options = {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: liteMode ? false : undefined,
    plugins: {
      legend: { display: false },
    },
    scales: {
      x: {
        beginAtZero: true,
        grid: { color: "rgba(255,255,255,0.04)" },
        ticks: { color: "#8b95a8" },
      },
      y: {
        grid: { display: false },
        ticks: { color: "#e8ecf1", font: { size: 12 } },
      },
    },
    onClick: (evt, elements) => {
      if (onClick && elements.length > 0) {
        const idx = elements[0].index;
        onClick(labels[idx]);
      }
    },
    ...(onClick && { onHover: (evt, elements) => {
      evt.native.target.style.cursor = elements.length > 0 ? "pointer" : "default";
    }}),
  };

  return (
    <div style={{ height: Math.max(200, data.length * 36 + 40) }}>
      <Bar data={chartData} options={options} />
    </div>
  );
}
