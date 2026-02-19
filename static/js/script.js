// Global variables
let priceChart = null;
let equityChart = null;
let currentResults = null;

// Initialize when document is ready
document.addEventListener("DOMContentLoaded", function () {
  console.log("EMA Backtester initialized");

  // Set up event listeners
  setupEventListeners();

  // Load initial data info
  loadDataInfo();
});

function setupEventListeners() {
  // Form submission
  document
    .getElementById("backtestForm")
    .addEventListener("submit", function (e) {
      e.preventDefault();
      runBacktest();
    });

  // Preset buttons
  document.querySelectorAll(".fib-preset, .conv-preset").forEach((btn) => {
    btn.addEventListener("click", function () {
      const fast = this.dataset.fast;
      const slow = this.dataset.slow;
      document.getElementById("fastPeriod").value = fast;
      document.getElementById("slowPeriod").value = slow;

      // Highlight active preset
      document.querySelectorAll(".fib-preset, .conv-preset").forEach((b) => {
        b.classList.remove("active");
      });
      this.classList.add("active");
    });
  });

  // Optimization button
  document.getElementById("optimizeBtn").addEventListener("click", function () {
    runOptimization();
  });

  // Compare button
  document.getElementById("compareBtn").addEventListener("click", function () {
    compareConventional();
  });

  // Export button
  document.getElementById("exportBtn").addEventListener("click", function () {
    exportResults();
  });

  // Reset zoom button
  document.getElementById("resetZoom").addEventListener("click", function () {
    if (priceChart) {
      priceChart.resetZoom();
    }
  });
}

function loadDataInfo() {
  fetch("/api/data-info")
    .then((response) => response.json())
    .then((data) => {
      document.getElementById("totalRecords").textContent =
        data.total_records || "...";
      document.getElementById("startDate").textContent =
        data.start_date || "...";
      document.getElementById("endDate").textContent = data.end_date || "...";
      document.getElementById("inSample").textContent =
        data.in_sample_records || "...";
      document.getElementById("outSample").textContent =
        data.out_sample_records || "...";
    })
    .catch((error) => console.error("Error loading data info:", error));
}

function runBacktest() {
  // Get form values
  const params = {
    fast_period: parseInt(document.getElementById("fastPeriod").value),
    slow_period: parseInt(document.getElementById("slowPeriod").value),
    period: document.getElementById("dataPeriod").value,
    initial_capital: parseFloat(
      document.getElementById("initialCapital").value
    ),
    spread: parseFloat(document.getElementById("spread").value) * 0.0001,
    slippage: parseFloat(document.getElementById("slippage").value) * 0.0001,
  };

  // Validate
  if (params.fast_period >= params.slow_period) {
    alert("Fast period must be less than slow period");
    return;
  }

  // Show loading
  showLoading(true);

  // Make API call
  fetch("/api/backtest", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  })
    .then((response) => response.json())
    .then((data) => {
      showLoading(false);

      if (data.success) {
        displayResults(data.results);
      } else {
        alert("Error: " + (data.error || "Unknown error"));
      }
    })
    .catch((error) => {
      showLoading(false);
      alert("Network error: " + error.message);
    });
}

function runOptimization() {
  const params = {
    period: document.getElementById("dataPeriod").value,
    initial_capital: parseFloat(
      document.getElementById("initialCapital").value
    ),
    spread: parseFloat(document.getElementById("spread").value) * 0.0001,
    slippage: parseFloat(document.getElementById("slippage").value) * 0.0001,
  };

  showLoading(true);

  fetch("/api/optimize-fibonacci", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  })
    .then((response) => response.json())
    .then((data) => {
      showLoading(false);

      if (data.success) {
        displayOptimizationResults(data.results);
      } else {
        alert("Error: " + (data.error || "Unknown error"));
      }
    })
    .catch((error) => {
      showLoading(false);
      alert("Network error: " + error.message);
    });
}

function compareConventional() {
  const params = {
    period: document.getElementById("dataPeriod").value,
    initial_capital: parseFloat(
      document.getElementById("initialCapital").value
    ),
    spread: parseFloat(document.getElementById("spread").value) * 0.0001,
    slippage: parseFloat(document.getElementById("slippage").value) * 0.0001,
  };

  showLoading(true);

  fetch("/api/compare-conventional", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  })
    .then((response) => response.json())
    .then((data) => {
      showLoading(false);

      if (data.success) {
        displayOptimizationResults(data.results, "Conventional Parameters");
      } else {
        alert("Error: " + (data.error || "Unknown error"));
      }
    })
    .catch((error) => {
      showLoading(false);
      alert("Network error: " + error.message);
    });
}

function displayResults(results) {
  currentResults = results;

  // Update metrics
  document.getElementById("totalReturn").textContent =
    results.total_return.toFixed(2) + "%";
  document.getElementById("sharpeRatio").textContent =
    results.sharpe_ratio.toFixed(2);
  document.getElementById("maxDrawdown").textContent =
    results.max_drawdown.toFixed(2) + "%";
  document.getElementById("winRate").textContent =
    results.win_rate.toFixed(2) + "%";
  document.getElementById("profitFactor").textContent =
    results.profit_factor.toFixed(2);
  document.getElementById("totalTrades").textContent = results.total_trades;
  document.getElementById("avgProfit").textContent =
    results.avg_profit_per_trade.toFixed(2) + "%";

  // Update charts
  updatePriceChart(results);
  updateEquityChart(results);

  // Update trades table
  updateTradesTable(results.trades);

  // Show results section
  document.getElementById("resultsSection").style.display = "block";

  // Scroll to results
  document
    .getElementById("resultsSection")
    .scrollIntoView({ behavior: "smooth" });
}

function updatePriceChart(results) {
  const ctx = document.getElementById("priceChart").getContext("2d");

  // Destroy existing chart if it exists
  if (priceChart) {
    priceChart.destroy();
  }

  // Prepare data
  const dates = results.dates;
  const prices = results.prices;
  const emaFast = results.ema_fast;
  const emaSlow = results.ema_slow;

  // Find crossover points for markers
  const buySignals = [];
  const sellSignals = [];

  for (let i = 1; i < dates.length; i++) {
    if (emaFast[i] > emaSlow[i] && emaFast[i - 1] <= emaSlow[i - 1]) {
      buySignals.push({ x: dates[i], y: prices[i] });
    }
    if (emaFast[i] < emaSlow[i] && emaFast[i - 1] >= emaSlow[i - 1]) {
      sellSignals.push({ x: dates[i], y: prices[i] });
    }
  }

  // Create chart
  priceChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: dates,
      datasets: [
        {
          label: "Close Price",
          data: prices,
          borderColor: "#2962ff",
          backgroundColor: "rgba(41, 98, 255, 0.1)",
          borderWidth: 2,
          pointRadius: 0,
          yAxisID: "y",
        },
        {
          label: `EMA Fast (${results.parameters.fast_period})`,
          data: emaFast,
          borderColor: "#4caf50",
          borderWidth: 1.5,
          borderDash: [5, 5],
          pointRadius: 0,
          yAxisID: "y",
        },
        {
          label: `EMA Slow (${results.parameters.slow_period})`,
          data: emaSlow,
          borderColor: "#f44336",
          borderWidth: 1.5,
          borderDash: [5, 5],
          pointRadius: 0,
          yAxisID: "y",
        },
        {
          label: "Buy Signal",
          data: buySignals,
          type: "scatter",
          backgroundColor: "#00ff00",
          borderColor: "#00ff00",
          pointRadius: 8,
          pointStyle: "triangle",
          rotation: 0,
          yAxisID: "y",
        },
        {
          label: "Sell Signal",
          data: sellSignals,
          type: "scatter",
          backgroundColor: "#ff0000",
          borderColor: "#ff0000",
          pointRadius: 8,
          pointStyle: "triangle",
          rotation: 180,
          yAxisID: "y",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: "index",
        intersect: false,
      },
      plugins: {
        zoom: {
          pan: {
            enabled: true,
            mode: "x",
          },
          zoom: {
            wheel: {
              enabled: true,
            },
            pinch: {
              enabled: true,
            },
            mode: "x",
          },
        },
        tooltip: {
          enabled: true,
          mode: "index",
          intersect: false,
        },
      },
      scales: {
        x: {
          display: true,
          title: {
            display: true,
            text: "Date",
          },
          ticks: {
            maxRotation: 45,
            minRotation: 45,
          },
        },
        y: {
          display: true,
          title: {
            display: true,
            text: "Price ($)",
          },
          beginAtZero: false,
        },
      },
    },
  });
}

function updateEquityChart(results) {
  const ctx = document.getElementById("equityChart").getContext("2d");

  // Destroy existing chart if it exists
  if (equityChart) {
    equityChart.destroy();
  }

  equityChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: results.dates,
      datasets: [
        {
          label: "Equity Curve",
          data: results.equity_curve,
          borderColor: "#4caf50",
          backgroundColor: "rgba(76, 175, 80, 0.1)",
          borderWidth: 2,
          fill: true,
          pointRadius: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        tooltip: {
          callbacks: {
            label: function (context) {
              return `Equity: $${context.parsed.y.toFixed(2)}`;
            },
          },
        },
      },
      scales: {
        x: {
          display: true,
          title: {
            display: true,
            text: "Date",
          },
        },
        y: {
          display: true,
          title: {
            display: true,
            text: "Equity ($)",
          },
          beginAtZero: false,
        },
      },
    },
  });
}

function updateTradesTable(trades) {
  const tbody = document.getElementById("tradesBody");
  tbody.innerHTML = "";

  if (!trades || trades.length === 0) {
    tbody.innerHTML =
      '<tr><td colspan="6" class="text-center">No trades executed</td></tr>';
    return;
  }

  trades.forEach((trade) => {
    const row = document.createElement("tr");
    const profitClass = trade.profit > 0 ? "text-success" : "text-danger";

    row.innerHTML = `
            <td>${trade.entry_date || "-"}</td>
            <td>${trade.exit_date || "-"}</td>
            <td>$${trade.entry_price ? trade.entry_price.toFixed(2) : "-"}</td>
            <td>$${trade.exit_price ? trade.exit_price.toFixed(2) : "-"}</td>
            <td class="${profitClass} fw-bold">${
      trade.profit_pct ? trade.profit_pct.toFixed(2) + "%" : "-"
    }</td>
            <td class="${profitClass} fw-bold">$${
      trade.profit ? trade.profit.toFixed(2) : "-"
    }</td>
        `;

    tbody.appendChild(row);
  });
}

function displayOptimizationResults(
  results,
  title = "Fibonacci Parameter Optimization"
) {
  const modalTitle = document.querySelector("#optimizationModal .modal-title");
  const tbody = document.getElementById("optimizationBody");

  modalTitle.textContent = title;
  tbody.innerHTML = "";

  if (!results || results.length === 0) {
    tbody.innerHTML =
      '<tr><td colspan="8" class="text-center">No results available</td></tr>';
  } else {
    results.forEach((result) => {
      const row = document.createElement("tr");

      // Color coding based on performance
      const returnClass =
        result.total_return > 0 ? "text-success" : "text-danger";
      const sharpeClass =
        result.sharpe_ratio > 1
          ? "text-success"
          : result.sharpe_ratio > 0
          ? "text-warning"
          : "text-danger";

      row.innerHTML = `
                <td><strong>${result.fast_period}</strong></td>
                <td><strong>${result.slow_period}</strong></td>
                <td class="${returnClass} fw-bold">${result.total_return.toFixed(
        2
      )}%</td>
                <td class="${sharpeClass} fw-bold">${result.sharpe_ratio.toFixed(
        2
      )}</td>
                <td class="text-danger">${result.max_drawdown.toFixed(2)}%</td>
                <td>${result.win_rate.toFixed(2)}%</td>
                <td>${result.profit_factor.toFixed(2)}</td>
                <td>${result.total_trades}</td>
            `;

      tbody.appendChild(row);
    });
  }

  // Show modal
  const modal = new bootstrap.Modal(
    document.getElementById("optimizationModal")
  );
  modal.show();
}

function exportResults() {
  if (!currentResults || !currentResults.trades) {
    alert("No results to export");
    return;
  }

  // Prepare data for export
  const exportData = currentResults.trades.map((trade) => ({
    "Entry Date": trade.entry_date,
    "Exit Date": trade.exit_date,
    "Entry Price": trade.entry_price?.toFixed(2),
    "Exit Price": trade.exit_price?.toFixed(2),
    "Profit %": trade.profit_pct?.toFixed(2),
    "Profit $": trade.profit?.toFixed(2),
  }));

  // Add summary
  exportData.unshift({
    "Entry Date": "=== SUMMARY ===",
    "Exit Date": "",
    "Entry Price": "",
    "Exit Price": "",
    "Profit %": "",
    "Profit $": "",
  });

  exportData.unshift({
    "Entry Date": `Total Return: ${currentResults.total_return.toFixed(2)}%`,
    "Exit Date": `Sharpe Ratio: ${currentResults.sharpe_ratio.toFixed(2)}`,
    "Entry Price": `Max DD: ${currentResults.max_drawdown.toFixed(2)}%`,
    "Exit Price": `Win Rate: ${currentResults.win_rate.toFixed(2)}%`,
    "Profit %": `Profit Factor: ${currentResults.profit_factor.toFixed(2)}`,
    "Profit $": `Total Trades: ${currentResults.total_trades}`,
  });

  // Convert to CSV
  const csv = convertToCSV(exportData);

  // Download
  const blob = new Blob([csv], { type: "text/csv" });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `backtest_results_${new Date()
    .toISOString()
    .slice(0, 19)
    .replace(/:/g, "-")}.csv`;
  a.click();
  window.URL.revokeObjectURL(url);
}

function convertToCSV(data) {
  if (data.length === 0) return "";

  const headers = Object.keys(data[0]);
  const rows = data.map((obj) =>
    headers.map((header) => obj[header]).join(",")
  );

  return [headers.join(","), ...rows].join("\n");
}

function showLoading(show) {
  const loadingEl = document.getElementById("loadingIndicator");
  const resultsEl = document.getElementById("resultsSection");

  if (show) {
    loadingEl.style.display = "block";
    resultsEl.style.display = "none";
  } else {
    loadingEl.style.display = "none";
  }
}

// Helper function to format dates
function formatDate(dateString) {
  return moment(dateString).format("YYYY-MM-DD");
}
