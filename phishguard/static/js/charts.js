function readChartData(elementId) {
  const element = document.querySelector(`#${elementId}`);
  if (!element) return null;

  try {
    const data = JSON.parse(element.textContent);
    if (!data || typeof data !== "object" || Array.isArray(data)) {
      throw new TypeError("Chart data must be a JSON object.");
    }
    return data;
  } catch (error) {
    console.error(`Unable to read chart data from #${elementId}.`, error);
    return { invalidChartData: true };
  }
}

function showChartMessage(canvasId, message) {
  const canvas = document.querySelector(`#${canvasId}`);
  if (canvas) canvas.hidden = true;
  const emptyMessage = document.querySelector(`[data-empty-for="${canvasId}"]`);
  if (emptyMessage) {
    emptyMessage.textContent = message;
    emptyMessage.hidden = false;
  }
}

function showChartError(canvasId, message, error) {
  console.error(`Chart "${canvasId}" could not be rendered.`, error || message);
  showChartMessage(canvasId, message);
}

function renderChart(canvasId, data, config, hasData, emptyMessage) {
  const canvas = document.querySelector(`#${canvasId}`);
  if (!canvas) {
    console.error(`Chart canvas #${canvasId} is missing.`);
    return;
  }
  if (!hasData) {
    showChartMessage(canvasId, emptyMessage);
    return;
  }
  try {
    canvas.hidden = false;
    new Chart(canvas, config(data));
  } catch (error) {
    showChartError(canvasId, "Chart data could not be rendered. Please refresh the page.", error);
  }
}

if (typeof Chart === "undefined") {
  document.querySelectorAll(".chart-empty").forEach((message) => {
    const canvas = document.querySelector(`#${message.dataset.emptyFor}`);
    if (canvas) canvas.hidden = true;
    message.textContent = "The locally bundled chart library could not be loaded.";
    message.hidden = false;
  });
} else {
  Chart.defaults.color = "#91a7bc";
  Chart.defaults.font.family = 'Inter, "Segoe UI", Arial, sans-serif';
  Chart.defaults.font.size = 10;

  const dashboard = readChartData("dashboard-chart-data");
  if (!dashboard && document.querySelector("#risk-distribution-chart")) {
    ["risk-distribution-chart", "daily-activity-chart", "average-score-chart"].forEach(
      (canvasId) => showChartError(canvasId, "Dashboard chart data is missing."),
    );
  } else if (dashboard && dashboard.invalidChartData) {
    ["risk-distribution-chart", "daily-activity-chart", "average-score-chart"].forEach(
      (canvasId) => showChartError(canvasId, "Dashboard chart data is invalid."),
    );
  } else if (dashboard) {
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
        showChartMessage(averageCanvas.id, "No scan data");
      } else if (typeof score !== "number" || !Number.isFinite(score) || score < 0 || score > 100) {
        showChartError(averageCanvas.id, "Average score data is invalid.");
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
  const analyticsChartIds = [
    "risk-comparison-chart",
    "indicator-chart",
    "quiz-performance-chart",
  ];
  if (!analytics && document.querySelector("#risk-comparison-chart")) {
    analyticsChartIds.forEach((canvasId) =>
      showChartError(canvasId, "Analytics chart data is missing."),
    );
  } else if (analytics && analytics.invalidChartData) {
    analyticsChartIds.forEach((canvasId) =>
      showChartError(canvasId, "Analytics chart data is invalid."),
    );
  } else if (analytics) {
    const comparison = analytics.riskComparison;
    if (
      !comparison
      || !Array.isArray(comparison.labels)
      || !Array.isArray(comparison.values)
      || !Array.isArray(comparison.counts)
      || comparison.labels.length !== comparison.values.length
      || comparison.labels.length !== comparison.counts.length
      || comparison.labels.some((label) => typeof label !== "string")
    ) {
      showChartError("risk-comparison-chart", "Risk comparison data is missing or invalid.");
    } else {
      const validCounts = comparison.counts.every(
        (count) => Number.isInteger(count) && count >= 0,
      );
      const validScores = comparison.values.every(
        (score, index) => comparison.counts[index] === 0
          ? score === null
          : typeof score === "number" && Number.isFinite(score) && score >= 0 && score <= 100,
      );
      if (!validCounts || !validScores) {
        showChartError("risk-comparison-chart", "Risk comparison values are invalid.");
      } else {
        const hasRiskData = comparison.counts.some((count) => count > 0);
        const chartData = {
          ...comparison,
          values: comparison.values.map(
            (score, index) => comparison.counts[index] > 0 ? score : null,
          ),
        };
        renderChart(
          "risk-comparison-chart",
          chartData,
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
                borderWidth: 1,
                minBarLength: 5,
                maxBarThickness: 45,
              }],
            },
            options: {
              responsive: true,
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
      }
    }

    const indicators = analytics.indicators;
    if (
      !indicators
      || !Array.isArray(indicators.labels)
      || !Array.isArray(indicators.values)
      || indicators.labels.length !== indicators.values.length
      || indicators.labels.some((label) => typeof label !== "string")
      || indicators.values.some((value) => !Number.isInteger(value) || value <= 0)
    ) {
      showChartError("indicator-chart", "Detection indicator data is missing or invalid.");
    } else {
      renderChart(
        "indicator-chart",
        indicators,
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
            responsive: true,
            indexAxis: "y",
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              x: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#1d3853" } },
              y: { grid: { display: false }, ticks: { autoSkip: false } },
            },
          },
        }),
        indicators.values.length > 0,
        "No detection indicators have been recorded yet.",
      );
    }

    const quiz = analytics.quizPerformance;
    if (
      !quiz
      || !Array.isArray(quiz.labels)
      || !Array.isArray(quiz.values)
      || quiz.labels.length !== quiz.values.length
      || quiz.labels.some((label) => typeof label !== "string" || !label)
      || quiz.values.some(
        (score) => typeof score !== "number" || !Number.isFinite(score) || score < 0 || score > 100,
      )
    ) {
      showChartError("quiz-performance-chart", "Quiz performance data is missing or invalid.");
    } else {
      renderChart(
        "quiz-performance-chart",
        quiz,
        (data) => ({
          type: "bar",
          data: {
            labels: data.labels.map((value, index) => {
              const date = new Date(value);
              return Number.isNaN(date.getTime())
                ? `Attempt ${index + 1}`
                : date.toLocaleString();
            }),
            datasets: [{
              label: "Quiz score (%)",
              data: data.values,
              backgroundColor: "#438dffb8",
              borderColor: "#39d6ee",
              borderWidth: 1,
              borderRadius: 5,
              minBarLength: 5,
              maxBarThickness: 48,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false },
              tooltip: {
                callbacks: {
                  label: (context) => ` Score: ${context.raw}%`,
                },
              },
            },
            scales: {
              x: { grid: { display: false } },
              y: {
                beginAtZero: true,
                max: 100,
                ticks: { callback: (value) => `${value}%` },
                grid: { color: "#1d3853" },
              },
            },
          },
        }),
        quiz.values.length > 0,
        "Complete the phishing quiz to build this chart from your saved results.",
      );
    }
  }
}
