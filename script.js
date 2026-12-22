const state = {
  cows: [],
  dashboard: null,
};

const loginOverlay = document.getElementById("loginOverlay");
const app = document.getElementById("app");
const loginForm = document.getElementById("loginForm");
const loginMessage = document.getElementById("loginMessage");
const logoutBtn = document.getElementById("logoutBtn");
const menuItems = document.querySelectorAll(".menu-item");
const pages = document.querySelectorAll(".page");
const openAddCowBtn = document.getElementById("openAddCow");
const cowFormCard = document.getElementById("cowFormCard");
const cowForm = document.getElementById("cowForm");
const saveSettingsBtn = document.getElementById("saveSettingsBtn");
const saveDeviceBtn = document.getElementById("saveDeviceBtn");
const refreshBtn = document.getElementById("refreshBtn");
let refreshTimer = null;

async function apiFetch(url, options = {}) {
  if (window.STATIC_DEMO === true) {
    return window.staticDemoApiFetch(url, options);
  }

  try {
    const requestOptions = {
      cache: "no-store",
      credentials: "same-origin",
      mode: "cors",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      ...options,
    };

    const response = await fetch(url, requestOptions);
    const text = await response.text();
    let data = {};

    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = {};
    }

    if (!response.ok) {
      const fallbackMessage =
        data.message || `Server aplikasi gagal memproses permintaan (HTTP ${response.status}).`;
      throw new Error(fallbackMessage);
    }

    return data;
  } catch (error) {
    if (window.location.protocol === "file:") {
      throw new Error("Halaman harus dibuka melalui alamat situs web (http atau https) agar login bisa mengakses API.");
    }

    if (error instanceof Error) {
      throw error;
    }

    throw new Error("Permintaan gagal. Pastikan server aplikasi sedang berjalan.");
  }
}

function setPage(pageName) {
  menuItems.forEach((item) => {
    item.classList.toggle("active", item.dataset.page === pageName);
  });

  pages.forEach((page) => {
    page.classList.toggle("active-page", page.id === `${pageName}Page`);
  });
}

function getStatusClass(status) {
  if (status === "Normal") return "good";
  if (status === "Cemas") return "warn";
  return "alert";
}

function renderAnalysisChart(series) {
  const chart = document.querySelector(".chart");
  if (!chart) return;

  const maxValue = Math.max(...series.map((item) => Number(item.value || 0)), 40);
  const items = series.length
    ? series
        .map(
          (item) => `
            <div class="bar-group">
              <span style="height: ${Math.max(18, (Number(item.value || 0) / maxValue) * 100)}%"></span>
              <label>${item.label}</label>
            </div>
          `
        )
        .join("")
    : '<div class="bar-group"><span style="height: 18%"></span><label>-</label></div>';

  chart.innerHTML = items;
}

function renderDashboard(data, analyticsData = { series: [] }) {
  const total = Number(data.total || 0);
  const normal = Number(data.normal || 0);
  const online = Number(data.online || 0);
  const alerts = Number(data.alerts || 0);

  document.getElementById("totalCows").textContent = total;
  document.getElementById("normalTempCount").textContent = normal;
  document.getElementById("onlineCollars").textContent = online;
  document.getElementById("alertCount").textContent = alerts;
  document.getElementById("avgTemp").textContent = `${Number(data.avg_temp || 0).toFixed(1)}°C`;
  document.getElementById("avgPulse").textContent = `${Math.round(Number(data.avg_pulse || 0))} bpm`;
  document.getElementById("iotStatus").textContent = data.iot_status || "Offline";

  renderAnalysisChart(Array.isArray(analyticsData.series) ? analyticsData.series : []);

  const collarList = document.getElementById("collarStatusList");
  const collarItems = Array.isArray(data.collars) ? data.collars : [];
  collarList.innerHTML = collarItems.length
    ? collarItems
        .map(
          (item) => `
            <li class="${item.status === "Online" ? "online" : "offline"}">
              <div>
                <strong>${item.name}</strong>
                <small>${item.status} · ${item.last_update}</small>
              </div>
            </li>
          `
        )
        .join("")
    : '<li class="offline"><div><strong>Belum ada data</strong><small>Kalung sapi belum terhubung.</small></div></li>';

  const warningList = document.getElementById("warningList");
  const warnings = Array.isArray(data.warnings) ? data.warnings : [];
  warningList.innerHTML = warnings.length
    ? warnings
        .map(
          (item) => `
            <li class="${item.kind === "alert" ? "alert" : "warning"}">
              <div>
                <strong>${item.name}</strong>
                <small>${item.message}</small>
              </div>
            </li>
          `
        )
        .join("")
    : '<li class="warning"><div><strong>Tidak ada peringatan</strong><small>Semua sapi dalam kondisi normal.</small></div></li>';
}

function renderManagement(cows) {
  const tableWrap = document.getElementById("cowTableWrap");

  if (!cows.length) {
    tableWrap.innerHTML = '<div class="empty-state">Belum ada data sapi yang ditambahkan.</div>';
    return;
  }

  tableWrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Nama</th>
          <th>Jenis</th>
          <th>Lokasi</th>
          <th>Suhu</th>
          <th>Status</th>
          <th>Kalung</th>
          <th>Aksi</th>
        </tr>
      </thead>
      <tbody>
        ${cows
          .map(
            (cow) => `
              <tr>
                <td>${cow.cattle_code}</td>
                <td>${cow.name}</td>
                <td>${cow.type}</td>
                <td>${cow.location}</td>
                <td>${Number(cow.temperature || 0).toFixed(1)}°C</td>
                <td><span class="badge ${getStatusClass(cow.status)}">${cow.status}</span></td>
                <td>${cow.collar}</td>
                <td><button class="delete-btn" data-id="${cow.id}">Hapus</button></td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;

  tableWrap.querySelectorAll(".delete-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const id = Number(button.dataset.id);
      if (!id) return;

      try {
        await apiFetch(`/api/cattle/${id}`, { method: "DELETE" });
        await loadDashboardAndCattle();
      } catch (error) {
        alert(error.message);
      }
    });
  });
}

function renderHistory(logs) {
  const tableWrap = document.getElementById("historyTableWrap");

  if (!logs.length) {
    tableWrap.innerHTML = '<div class="empty-state">Belum ada log sensor.</div>';
    return;
  }

  tableWrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Sapi</th>
          <th>Suhu</th>
          <th>Detak</th>
          <th>Baterai</th>
          <th>Sinyal</th>
          <th>Waktu</th>
        </tr>
      </thead>
      <tbody>
        ${logs
          .map(
            (log) => `
              <tr>
                <td>${log.cattle_name}</td>
                <td>${Number(log.temperature).toFixed(1)}°C</td>
                <td>${log.pulse} bpm</td>
                <td>${log.battery_level}%</td>
                <td>${log.signal_strength}%</td>
                <td>${new Date(log.created_at).toLocaleString("id-ID")}</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function populateSettings(settings) {
  document.getElementById("sensorTemp").checked = Boolean(settings.sensor_temp);
  document.getElementById("sensorPulse").checked = Boolean(settings.sensor_pulse);
  document.getElementById("gpsTracking").checked = Boolean(settings.gps_tracking);
  document.getElementById("smsAlert").checked = Boolean(settings.sms_alert);
  document.getElementById("whatsappAlert").checked = Boolean(settings.whatsapp_alert);
  document.getElementById("autoSync").checked = Boolean(settings.auto_sync);
  document.getElementById("tempLowLimit").value = Number(settings.temp_low_limit || 36.5);
  document.getElementById("tempHighLimit").value = Number(settings.temp_high_limit || 39.5);
}

function populateIoTSettings(device) {
  if (!device) return;
  document.getElementById("deviceId").value = device.device_id || "ESP32-KANDANG-01";
  document.getElementById("deviceName").value = device.device_name || "ESP32 Kandang Utama";
  document.getElementById("deviceApiKey").value = device.api_key || "iot-kandang-2026";
}

async function loadDashboardAndCattle() {
  try {
    const [dashboardData, cattleData, analyticsData, logsData] = await Promise.all([
      apiFetch("/api/dashboard"),
      apiFetch("/api/cattle"),
      apiFetch("/api/analytics"),
      apiFetch("/api/logs"),
    ]);

    state.dashboard = dashboardData;
    state.cows = cattleData.cattle || [];

    renderDashboard(dashboardData, analyticsData);
    renderManagement(state.cows);
    renderHistory(logsData.logs || []);
  } catch (error) {
    console.error(error);
  }
}

function startAutoRefresh() {
  if (refreshTimer) {
    clearInterval(refreshTimer);
  }

  refreshTimer = setInterval(() => {
    loadDashboardAndCattle();
  }, 15000);
}

async function loadSettings() {
  const [settingsData, iotData] = await Promise.all([
    apiFetch("/api/settings"),
    apiFetch("/api/iot/status"),
  ]);

  populateSettings(settingsData);
  populateIoTSettings(iotData);
}

menuItems.forEach((item) => {
  item.addEventListener("click", () => setPage(item.dataset.page));
});

openAddCowBtn.addEventListener("click", () => {
  cowFormCard.classList.toggle("hidden");
});

refreshBtn.addEventListener("click", async () => {
  await loadDashboardAndCattle();
});

cowForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const name = document.getElementById("cowName").value.trim();
  const cattleCode = document.getElementById("cowId").value.trim();
  const location = document.getElementById("cowLocation").value.trim();
  const type = document.getElementById("cowType").value.trim();

  if (!name || !cattleCode || !location || !type) {
    alert("Semua field wajib diisi.");
    return;
  }

  try {
    await apiFetch("/api/cattle", {
      method: "POST",
      body: JSON.stringify({
        name,
        cattle_code: cattleCode,
        type,
        location,
      }),
    });

    cowForm.reset();
    cowFormCard.classList.add("hidden");
    await loadDashboardAndCattle();
  } catch (error) {
    alert(error.message);
  }
});

saveSettingsBtn.addEventListener("click", async () => {
  const payload = {
    temp_low_limit: Number(document.getElementById("tempLowLimit").value || 36.5),
    temp_high_limit: Number(document.getElementById("tempHighLimit").value || 39.5),
    sms_alert: document.getElementById("smsAlert").checked,
    whatsapp_alert: document.getElementById("whatsappAlert").checked,
    sensor_temp: document.getElementById("sensorTemp").checked,
    sensor_pulse: document.getElementById("sensorPulse").checked,
    gps_tracking: document.getElementById("gpsTracking").checked,
    auto_sync: document.getElementById("autoSync").checked,
  };

  try {
    await apiFetch("/api/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    alert("Pengaturan berhasil disimpan.");
  } catch (error) {
    alert(error.message);
  }
});

saveDeviceBtn.addEventListener("click", async () => {
  const payload = {
    device_id: document.getElementById("deviceId").value.trim(),
    device_name: document.getElementById("deviceName").value.trim(),
    api_key: document.getElementById("deviceApiKey").value.trim(),
  };

  try {
    const result = await apiFetch("/api/iot/status", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    populateIoTSettings(result);
    alert("Koneksi perangkat IoT berhasil disimpan.");
  } catch (error) {
    alert(error.message);
  }
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value.trim();

  if (window.location.protocol === "file:") {
    loginMessage.textContent = "Buka sistem melalui alamat situs web (http atau https) agar login bisa berfungsi.";
    return;
  }

  try {
    const response = await apiFetch("/api/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });

    if (response.success) {
      loginOverlay.classList.add("hidden");
      app.classList.remove("hidden");
      loginMessage.textContent = "";
      setPage("dashboard");
      await loadDashboardAndCattle();
      await loadSettings();
      startAutoRefresh();
    }
  } catch (error) {
    loginMessage.textContent = error.message;
  }
});

logoutBtn.addEventListener("click", () => {
  app.classList.add("hidden");
  loginOverlay.classList.remove("hidden");
  loginForm.reset();
  document.getElementById("username").value = "pemilikkandang";
  document.getElementById("password").value = "KandangA01";
  loginMessage.textContent = "";
  if (refreshTimer) {
    clearInterval(refreshTimer);
    refreshTimer = null;
  }
});

setPage("dashboard");
