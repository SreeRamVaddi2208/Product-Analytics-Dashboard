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

export function BarChart({ data = [], xKey, yKey, label = "" }) {
  const { liteMode } = useBandwidth();
  const chartData = {
    labels: data.map((d) => d[xKey] || ""),
    datasets: [
      {
        label: label || yKey,
        data: data.map((d) => d[yKey]),
        backgroundColor: "rgba(0, 200, 83, 0.65)",
        borderColor: "#00c853",
        borderWidth: 1,
        borderRadius: 6,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: liteMode ? false : undefined,
    plugins: {
      legend: { display: false },
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { color: "#8b95a8" },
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
      <Bar data={chartData} options={options} />
    </div>
  );
}
