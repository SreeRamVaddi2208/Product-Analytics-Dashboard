import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { useBandwidth } from "../contexts/BandwidthContext";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

export function LineChart({ data = [], xKey, yKey, label = "", fill = false }) {
  const { liteMode } = useBandwidth();
  const labels = data.map((d) => {
    const val = d[xKey];
    if (!val) return "";
    const date = new Date(val);
    return isNaN(date)
      ? val
      : date.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
  });

  const chartData = {
    labels,
    datasets: [
      {
        label: label || yKey,
        data: data.map((d) => d[yKey]),
        borderColor: "#00c853",
        backgroundColor: fill
          ? "rgba(0, 200, 83, 0.08)"
          : "transparent",
        fill,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 5,
        pointBackgroundColor: "#00c853",
        borderWidth: 2,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: liteMode ? false : undefined,
    plugins: {
      legend: { display: false },
      tooltip: { mode: "index", intersect: false },
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { color: "#8b95a8", maxTicksLimit: 10 },
      },
      y: {
        beginAtZero: true,
        grid: { color: "rgba(255,255,255,0.04)" },
        ticks: { color: "#8b95a8" },
      },
    },
  };

  return (
    <div style={{ height: 260 }}>
      <Line data={chartData} options={options} />
    </div>
  );
}
