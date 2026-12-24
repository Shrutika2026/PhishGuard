function readChartData(elementId) {
  const element = document.querySelector(`#${elementId}`);
  return element ? JSON.parse(element.textContent) : null;
}

function showChartEmpty(canvas, message) {
  canvas.hidden = true;
  const emptyMessage = document.querySelector(`[data-empty-for="${canvas.id}"]`);
  if (emptyMessage) {
    emptyMessage.textContent = message;
    emptyMessage.hidden = false;
  }
}

function renderChart(canvasId, data, config, hasData, emptyMessage) {
  const canvas = document.querySelector(`#${canvasId}`);
  if (!canvas) return;
  if (!hasData) {
    showChartEmpty(canvas, emptyMessage);
    return;
  }
  new Chart(canvas, config(data));
}

if (typeof Chart === "undefined") {
  document.querySelectorAll(".chart-empty").forEach((message) => {
    message.textContent = "The locally bundled chart library could not be loaded.";
    message.hidden = false;
  });
} else {
  Chart.defaults.color = "#91a7bc";
  Chart.defaults.font.family = 'Inter, "Segoe UI", Arial, sans-serif';
  Chart.defaults.font.size = 10;

  const dashboard = readChartData("dashboard-chart-data");
  if (dashboard) {
    const riskTotal = dashboard.riskDistribution.values.reduce((sum, value) => sum + value, 0);
    renderChart(
      "risk-distribution-chart",
      dashboard.riskDistribution,
      (data) => ({
        type: "doughnut",
        data: {
          labels: data.labels,
          datasets: [{
            data: data.values,
            backgroundColor: ["#438dff", "#ffbf69", "#ff7185"],
            borderColor: "#0c1d32",
            borderWidth: 4,
            hoverOffset: 5,
          }],
        },
        options: {
          maintainAspectRatio: false,
          cutout: "70%",
          plugins: {
            legend: {
              position: "right",
              labels: { usePointStyle: true, pointStyle: "circle", padding: 18 },
            },
          },
        },
      }),
      riskTotal > 0,
      "No saved scans are available for this chart yet.",
    );

    const activityTotal = dashboard.dailyActivity.values.reduce((sum, value) => sum + value, 0);
    renderChart(
      "daily-activity-chart",
      dashboard.dailyActivity,
      (data) => ({
        type: "line",
        data: {
          labels: data.labels,
          datasets: [{
            label: "Scans",
            data: data.values,
            borderColor: "#39d6ee",
            backgroundColor: "rgba(57, 214, 238, .12)",
            borderWidth: 2,
            pointRadius: 2,
            pointHoverRadius: 5,
            fill: true,
            tension: .35,
          }],
        },
        options: {
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false }, ticks: { maxTicksLimit: 7, maxRotation: 0 } },
            y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#1d3853" } },
          },
        },
      }),
      activityTotal > 0,
      "No scan activity is available for this period.",
    );

    const averageCanvas = document.querySelector("#average-score-chart");
    if (averageCanvas) {
      const score = dashboard.averageScore;
      if (score === null) {
        showChartEmpty(averageCanvas, "No scan data");
      } else {
        new Chart(averageCanvas, {
          type: "doughnut",
          data: {
            labels: ["Average score", "Remaining scale"],
            datasets: [{
              data: [score, Math.max(0, 100 - score)],
              backgroundColor: ["#39d6ee", "#18344c"],
              borderWidth: 0,
              circumference: 270,
              rotation: 225,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "76%",
            plugins: { legend: { display: false }, tooltip: { enabled: false } },
          },
        });
      }
    }
  }

  const analytics = readChartData("analytics-chart-data");
  if (analytics) {
    const hasRiskData = analytics.riskComparison.values.some((value) => value !== null);
    renderChart(
      "risk-comparison-chart",
      analytics.riskComparison,
      (data) => ({
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [{
            label: "Average score",
            data: data.values,
            counts: data.counts,
            backgroundColor: ["#438dffcc", "#ffbf69cc", "#ff7185cc"],
            borderRadius: 5,
            maxBarThickness: 45,
          }],
        },
        options: {
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: (context) => {
                  const count = context.dataset.counts[context.dataIndex];
                  return ` Average ${context.raw}/100 · ${count} saved scan${count === 1 ? "" : "s"}`;
                },
              },
            },
          },
          scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, max: 100, grid: { color: "#1d3853" } },
          },
        },
      }),
      hasRiskData,
      "No saved scans are available for this comparison.",
    );

    renderChart(
      "indicator-chart",
      analytics.indicators,
      (data) => ({
        type: "bar",
        data: {
          labels: data.labels,
          datasets: [{
            label: "Recorded signals",
            data: data.values,
            backgroundColor: "#438dffb8",
            borderRadius: 4,
            maxBarThickness: 23,
          }],
        },
        options: {
          indexAxis: "y",
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#1d3853" } },
            y: { grid: { display: false }, ticks: { autoSkip: false } },
          },
        },
      }),
      analytics.indicators.values.length > 0,
      "No detection indicators have been recorded yet.",
    );

    renderChart(
      "quiz-performance-chart",
      analytics.quizPerformance,
      (data) => ({
        type: "line",
        data: {
          labels: data.labels.map((value) => new Date(value).toLocaleDateString()),
          datasets: [{
            label: "Quiz score",
            data: data.values,
            borderColor: "#438dff",
            backgroundColor: "rgba(67, 141, 255, .13)",
            pointBackgroundColor: "#39d6ee",
            pointRadius: 4,
            borderWidth: 2,
            fill: true,
            tension: .25,
          }],
        },
        options: {
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false } },
            y: { beginAtZero: true, max: 100, grid: { color: "#1d3853" } },
          },
        },
      }),
      analytics.quizPerformance.values.length > 0,
      "Complete the phishing quiz to build this chart from your saved results.",
    );
  }
}
