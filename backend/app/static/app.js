// Asks the backend for new data every 2 seconds and updates the page.

const el = (id) => document.getElementById(id);
const SOURCES = {
  simulator: "Simulated data from the Python simulator.",
  wokwi: "Simulated data from the Wokwi ESP32.",
  esp32: "Data from a physical ESP32.",
};
const STATUS_TEXT = { DRY: "Dry: needs water", OK: "Good", WET: "Very wet" };

function setConnection(online, text) {
  el("connection").textContent = text;
  el("connection").className = "connection " + (online ? "online" : "offline");
}

function showLatest(data) {
  const reading = data.reading;
  if (!reading) return setConnection(false, "Waiting for data");

  const time = new Date(reading.received_at).toLocaleTimeString();
  setConnection(data.online, data.online ? `Device online, ${time}` : `Device offline since ${time}`);

  el("moisture").textContent = reading.soil_moisture.toFixed(1);
  el("water").style.height = reading.soil_moisture + "%";
  el("soil-status").textContent = STATUS_TEXT[data.soil_status];
  el("temperature").textContent = reading.temperature.toFixed(1);
  el("humidity").textContent = reading.humidity.toFixed(1);
  el("pump").textContent = reading.pump === "ON" ? "Watering" : "Stopped";
  el("source").textContent = SOURCES[reading.source];

  el("alert").hidden = !data.alert;
  el("alert").textContent = data.alert || "";

  document.querySelectorAll("[data-mode]").forEach((button) => {
    button.setAttribute("aria-pressed", button.dataset.mode === reading.mode);
  });
}

function drawChart(readings) {
  const left = 60, right = 630, top = 10, bottom = 180;
  const y = (value) => bottom - (value / 100) * (bottom - top);
  const step = (right - left) / 59;

  let svg = "";
  for (const value of [0, 50, 100]) {
    svg += `<line x1="${left}" x2="${right}" y1="${y(value)}" y2="${y(value)}" stroke="#d5dccf"/>
            <text x="${left - 6}" y="${y(value) + 4}" text-anchor="end">${value}%</text>`;
  }
  svg += `<line x1="${left}" x2="${right}" y1="${y(35)}" y2="${y(35)}" stroke="#a63d12" stroke-dasharray="4 4"/>
          <text x="${left + 4}" y="${y(35) + 20}">Dry below 35%</text>`;

  // The newest reading is always at the right edge.
  const points = readings.map((r, i) => {
    const x = right - (readings.length - 1 - i) * step;
    return `${x.toFixed(1)},${y(r.soil_moisture).toFixed(1)}`;
  });
  svg += `<polyline points="${points.join(" ")}" fill="none" stroke="#2b7fae" stroke-width="2.5"/>`;
  el("chart").innerHTML = svg;
}

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  return response.json();
}

async function refresh() {
  try {
    const [latest, history] = await Promise.all([getJson("/api/latest"), getJson("/api/history")]);
    showLatest(latest);
    drawChart(history);
  } catch {
    setConnection(false, "Cannot reach the backend");
  }
}

async function sendMode(mode) {
  el("message").textContent = `Sending ${mode}...`;
  try {
    const response = await fetch("/api/pump", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode }),
    });
    const body = await response.json();
    el("message").textContent = response.ok
      ? `${mode} sent. The highlighted button changes when the device confirms.`
      : `Not sent: ${body.error}`;
  } catch {
    el("message").textContent = "Not sent: cannot reach the backend.";
  }
}

document.querySelectorAll("[data-mode]").forEach((button) => {
  button.addEventListener("click", () => sendMode(button.dataset.mode));
});
refresh();
setInterval(refresh, 2000);
