const incidentRows = document.getElementById("incident-rows");
const incidentMessage = document.getElementById("incident-message");
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function loadIncidents() {
  const response = await fetch("/api/incidents");
  const rows = await response.json();
  incidentRows.innerHTML = rows.map(item => {
    const next = item.status === "OPEN" ? "PROCESSING" : item.status === "PROCESSING" ? "RESOLVED" : "";
    const order = item.maintenance_order ? escapeHtml(item.maintenance_order.order_code) : "";
    return `<tr><td>${escapeHtml(item.incident_code)}</td><td>${escapeHtml(item.vehicle_code)}<br>${escapeHtml(item.license_plate)}</td><td><strong>${escapeHtml(item.title)}</strong><br><small>${escapeHtml(item.description)}</small></td><td>${escapeHtml(item.severity)}</td><td>${escapeHtml(item.status)}${order ? `<br><small>Phiếu: ${order}</small>` : ""}</td><td class="actions">${next ? `<button data-action="status" data-id="${item.id}" data-status="${next}">→ ${next}</button>` : ""}${!order && item.status !== "RESOLVED" ? `<button class="secondary" data-action="order" data-id="${item.id}">Tạo phiếu bảo trì</button>` : ""}</td></tr>`;
  }).join("") || '<tr><td colspan="6">Chưa có báo cáo sự cố.</td></tr>';
}
document.getElementById("incident-form").addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget));
  data.vehicle_id = Number(data.vehicle_id);
  const response = await fetch("/api/incidents", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const result = await response.json();
  incidentMessage.textContent = response.ok ? "Đã tạo báo cáo sự cố." : result.error;
  if (response.ok) { event.currentTarget.reset(); loadIncidents(); }
});
incidentRows.addEventListener("click", async event => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  let response;
  if (button.dataset.action === "status") {
    response = await fetch(`/api/incidents/${button.dataset.id}/status`, {method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({status:button.dataset.status})});
  } else {
    const title = prompt("Nhập tiêu đề phiếu bảo trì:");
    if (!title) return;
    response = await fetch(`/api/incidents/${button.dataset.id}/maintenance-order`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title})});
  }
  const result = await response.json();
  incidentMessage.textContent = response.ok ? "Đã cập nhật dữ liệu." : result.error;
  loadIncidents();
});
document.getElementById("reload-incidents").addEventListener("click", loadIncidents);
loadIncidents();