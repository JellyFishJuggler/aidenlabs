const API_BASE = "http://127.0.0.1:8000";

const patientIdInput = document.getElementById("patientId");
const loadBtn = document.getElementById("loadBtn");
const symptomForm = document.getElementById("symptomForm");
const descriptionInput = document.getElementById("description");
const severityInput = document.getElementById("severity");
const severityValue = document.getElementById("severityValue");
const timestampInput = document.getElementById("timestamp");
const submitBtn = document.getElementById("submitBtn");
const alertBanner = document.getElementById("alertBanner");
const tableBody = document.getElementById("tableBody");
const emptyState = document.getElementById("emptyState");
const trendChartCanvas = document.getElementById("trendChart");

let trendChart = null;

// Update severity range label
severityInput.addEventListener("input", () => {
  severityValue.textContent = severityInput.value;
});

function showAlert(message, type) {
  alertBanner.textContent = message;
  alertBanner.className = `alert ${type}`;
  alertBanner.classList.remove("hidden");
}

function hideAlert() {
  alertBanner.classList.add("hidden");
}

function severityClass(severity) {
  if (severity <= 3) return "sev-low";
  if (severity <= 7) return "sev-medium";
  return "sev-high";
}

function renderTable(logs) {
  tableBody.innerHTML = "";

  if (!logs || logs.length === 0) {
    emptyState.classList.remove("hidden");
    return;
  }

  emptyState.classList.add("hidden");

  // Backend returns ascending order, so latest is at the bottom.
  logs.forEach((log) => {
    const row = document.createElement("tr");

    const tsCell = document.createElement("td");
    tsCell.textContent = new Date(log.timestamp).toLocaleString();
    row.appendChild(tsCell);

    const descCell = document.createElement("td");
    descCell.textContent = log.description;
    row.appendChild(descCell);

    const sevCell = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `severity-badge ${severityClass(log.severity)}`;
    badge.textContent = log.severity;
    sevCell.appendChild(badge);
    row.appendChild(sevCell);

    tableBody.appendChild(row);
  });
}

function renderChart(trends) {
  if (trendChart) {
    trendChart.destroy();
    trendChart = null;
  }

  const ctx = trendChartCanvas.getContext("2d");

  if (!trends || trends.length === 0) {
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    return;
  }

  trendChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: trends.map((t) => t.date),
      datasets: [
        {
          label: "Average Severity",
          data: trends.map((t) => t.avg_severity),
          borderColor: "#2563eb",
          backgroundColor: "rgba(37, 99, 235, 0.1)",
          fill: true,
          tension: 0.3,
          pointRadius: 4,
          pointBackgroundColor: "#2563eb",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          min: 0,
          max: 10,
          title: {
            display: true,
            text: "Avg Severity",
          },
        },
      },
      plugins: {
        legend: {
          display: false,
        },
        tooltip: {
          callbacks: {
            label: (ctx) => `Avg: ${ctx.parsed.y}`,
          },
        },
      },
    },
  });
}

async function loadLogs(patientId) {
  hideAlert();

  try {
    const [logsRes, trendsRes] = await Promise.all([
      fetch(`${API_BASE}/patients/${encodeURIComponent(patientId)}/symptoms`),
      fetch(`${API_BASE}/patients/${encodeURIComponent(patientId)}/trends`),
    ]);

    if (!logsRes.ok) {
      throw new Error(`Failed to load logs: ${logsRes.status}`);
    }
    if (!trendsRes.ok) {
      throw new Error(`Failed to load trends: ${trendsRes.status}`);
    }

    const logs = await logsRes.json();
    const trends = await trendsRes.json();

    renderTable(logs);
    renderChart(trends);
  } catch (err) {
    showAlert(`Error loading logs: ${err.message}`, "error");
  }
}

async function submitSymptom(e) {
  e.preventDefault();
  hideAlert();

  const patientId = patientIdInput.value.trim();
  const description = descriptionInput.value.trim();
  const severity = parseInt(severityInput.value, 10);
  const timestamp = timestampInput.value;

  // Basic client-side validation
  if (!patientId) {
    showAlert("Patient ID is required.", "error");
    return;
  }
  if (!description) {
    showAlert("Description is required.", "error");
    return;
  }
  if (isNaN(severity) || severity < 1 || severity > 10) {
    showAlert("Severity must be between 1 and 10.", "error");
    return;
  }

  const body = {
    patient_id: patientId,
    description: description,
    severity: severity,
  };

  // Include timestamp only if provided (backend defaults to current UTC)
  if (timestamp) {
    body.timestamp = new Date(timestamp).toISOString();
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Logging...";

  try {
    const res = await fetch(`${API_BASE}/symptoms`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (res.ok) {
      const data = await res.json();
      showAlert(`Symptom logged successfully (ID: ${data.data.id}).`, "success");
      descriptionInput.value = "";
      timestampInput.value = "";
      await loadLogs(patientId);
    } else {
      let errorMsg = `Server error (${res.status})`;
      try {
        const errData = await res.json();
        if (errData.detail) {
          if (Array.isArray(errData.detail)) {
            errorMsg = errData.map((d) => d.msg || d).join(", ");
          } else if (typeof errData.detail === "string") {
            errorMsg = errData.detail;
          } else {
            errorMsg = JSON.stringify(errData.detail);
          }
        }
      } catch (_) {
        // Ignore parse errors; use generic message
      }
      showAlert(errorMsg, "error");
    }
  } catch (err) {
    showAlert(
      "Network error: could not reach the server. Please check if the backend is running.",
      "error"
    );
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Log Symptom";
  }
}

loadBtn.addEventListener("click", () => {
  loadLogs(patientIdInput.value.trim());
});

symptomForm.addEventListener("submit", submitSymptom);

// Auto-load logs for P1 on page load
loadLogs("P1");
