const money = value => Number(value || 0).toLocaleString("vi-VN") + " đ";
const reportMessage = document.getElementById("report-message");
const yearSelect = document.getElementById("year-filter");

async function json(url) {
  const response = await fetch(url);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Không thể tải báo cáo.");
  return data;
}

async function loadReports() {
  try {
    const year = yearSelect.value;
    const summary = await json("/api/reports/summary" + (year ? "?year=" + year : ""));
    document.getElementById("completed-orders").textContent = summary.completed_orders;
    document.getElementById("total-cost").textContent = money(summary.total_cost);
    document.getElementById("average-cost").textContent = money(summary.average_cost);
    document.getElementById("vehicle-count").textContent = summary.vehicle_count;

    const vehicles = await json("/api/reports/by-vehicle" + (year ? "?year=" + year : ""));
    document.getElementById("vehicle-report").innerHTML = vehicles.map(v =>
      `<tr><td>${v.vehicle_code}</td><td>${v.license_plate}</td><td>${v.completed_orders}</td><td>${money(v.labor_cost)}</td><td>${money(v.material_cost)}</td><td>${money(v.total_cost)}</td><td><button data-history="${v.vehicle_id}">Xem</button></td></tr>`
    ).join("");
    const period = document.getElementById("period-filter").value;
    const periods = await json("/api/reports/by-period?period=" + period + (year ? "&year=" + year : ""));
    document.getElementById("period-report").innerHTML = periods.map(p =>
      `<tr><td>${p.period}</td><td>${p.completed_orders}</td><td>${money(p.labor_cost)}</td><td>${money(p.material_cost)}</td><td>${money(p.total_cost)}</td></tr>`
    ).join("");
    document.querySelectorAll("[data-history]").forEach(button => button.addEventListener("click", () => loadHistory(button.dataset.history)));
    reportMessage.textContent = "";
  } catch (error) { reportMessage.textContent = error.message; }
}

async function loadHistory(id) {
  try {
    const result = await json("/api/reports/vehicle-history/" + id);
    const orders = result.maintenance_history.map(o => `<li>${o.order_code} – ${o.title} – ${o.status} – ${money(o.total_cost)}</li>`).join("");
    const incidents = result.incident_history.map(i => `<li>${i.incident_code} – ${i.title} – ${i.status}</li>`).join("");
    document.getElementById("history-content").innerHTML = `<h3>${result.vehicle.vehicle_code} – ${result.vehicle.license_plate}</h3><h4>Phiếu bảo trì</h4><ul>${orders || "<li>Chưa có lịch sử</li>"}</ul><h4>Sự cố</h4><ul>${incidents || "<li>Chưa có sự cố</li>"}</ul>`;
  } catch (error) { reportMessage.textContent = error.message; }
}

async function initReports() {
  const currentYear = new Date().getFullYear();
  yearSelect.innerHTML = '<option value="">Tất cả năm</option>' + Array.from({length: 6}, (_, i) => `<option value="${currentYear-i}">${currentYear-i}</option>`).join("");
  const vehicles = await json("/api/vehicles");
  document.getElementById("history-vehicle").innerHTML = vehicles.map(v => `<option value="${v.id}">${v.vehicle_code} – ${v.license_plate}</option>`).join("");
  document.getElementById("history-vehicle").addEventListener("change", e => loadHistory(e.target.value));
  if (vehicles.length) await loadHistory(vehicles[0].id);
  await loadReports();
}
yearSelect.addEventListener("change", loadReports);
document.getElementById("period-filter").addEventListener("change", loadReports);
initReports().catch(error => reportMessage.textContent = error.message);
