import { Doughnut } from "react-chartjs-2";
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from "chart.js";
import { useBandwidth } from "../contexts/BandwidthContext";

ChartJS.register(ArcElement, Tooltip, Legend);

const COLORS = [
  "#00c853",
  "#00897b",
  "#26a69a",
  "#66bb6a",
  "#009688",
  "#4db6ac",
  "#81c784",
  "#00bfa5",
];

export function DonutChart({ data = [], labelKey, valueKey }) {
  const { liteMode } = useBandwidth();
  const chartData = {
    labels: data.map((d) => d[labelKey] || ""),
    datasets: [
      {
        data: data.map((d) => d[valueKey]),
        backgroundColor: COLORS.slice(0, data.length),
        borderWidth: 0,
        hoverOffset: 6,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "65%",
    animation: liteMode ? false : undefined,
    plugins: {
      legend: {
        position: "bottom",
        labels: {
          padding: 14,
          usePointStyle: true,
          color: "#8b95a8",
          font: { size: 12 },
        },
      },
    },
  };

  return (
    <div style={{ height: 260 }}>
      <Doughnut data={chartData} options={options} />
    </div>
  );
}
