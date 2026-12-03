// SeverityChart.jsx
import { useEffect } from "react";
import { Chart } from "chart.js";

const severityColors = {
  Critical: "#ff3333",
  High: "#800000",
  Medium: "#ffa500",
  Low: "#ffcc00",
  Info: "#0059b3",
};

const SeverityChart = ({ data }) => {
  useEffect(() => {
    const canvas = document.getElementById("myDonutChart");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    if (window.myChart) {
      window.myChart.destroy();
    }

    const severityLabels = Object.keys(severityColors);
    // const severityCounts = severityLabels.map(label => data[label] || 0);
const severityCounts = severityLabels.map(label => data[label] || 0);


// check if all values are zero
const allZero = severityCounts.every(count => count === 0);

// if all zero, give equal distribution (1 for each)
const chartValues = allZero ? severityLabels.map(() => 1) : severityCounts;


    const backgroundColors = severityLabels.map(label => severityColors[label]);

    const chartData = {
      labels: severityLabels,
      datasets: [
        {
          data: chartValues,
          backgroundColor: backgroundColors,
          hoverBackgroundColor: backgroundColors.map(color => `${color}80`),
        },
      ],
    };

    const chartOptions = {
      responsive: true,
      plugins: {
        legend: {
          position: "top",
          labels: {
            boxWidth: 20,
            padding: 10,
          },
        },
        tooltip: {
          callbacks: {
            label: (tooltipItem) =>
              `${tooltipItem.label}: ${tooltipItem.raw}`,
          },
        },
      },
    };

    window.myChart = new Chart(ctx, {
      type: "doughnut",
      data: chartData,
      options: chartOptions,
    });

    return () => {
      if (window.myChart) {
        window.myChart.destroy();
      }
    };
  }, [data]);

  return <canvas id="myDonutChart" width="400" height="400"></canvas>;
};

export default SeverityChart;
