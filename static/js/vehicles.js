const vehicleRows = document.getElementById("vehicle-rows");
const vehicleMessage = document.getElementById("vehicle-message");
const vehicleForm = document.getElementById("vehicle-form");
const odoVehicle = document.getElementById("odo-vehicle");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
}

async function loadVehicles() {
  const status = document.getElementById("status-filter").value;
  const response = await fetch("/api/vehicles" + (status ? "?status=" + encodeURIComponent(status) : ""));
  const vehicles = await response.json();
  if (!response.ok) throw new Error(vehicles.error || "Không tải được danh sách phương tiện.");
  vehicleRows.innerHTML = vehicles.map(v => `<tr><td>${esc(v.vehicle_code)}</td><td>${esc(v.license_plate)}</td><td>${esc(v.vehicle_type)}</td><td>${Number(v.current_odo).toLocaleString("vi-VN")}</td><td>${esc(v.vehicle_status)}</td><td>${esc(v.maintenance_status)}</td><td><button type="button" data-edit="${v.id}">Sửa</button></td></tr>`).join("");
  odoVehicle.innerHTML = vehicles.map(v => `<option value="${v.id}">${esc(v.vehicle_code)} – ${esc(v.license_plate)} (ODO ${v.current_odo})</option>`).join("");
  vehicleRows.querySelectorAll("[data-edit]").forEach(button => button.addEventListener("click", () => editVehicle(button.dataset.edit)));
}

async function editVehicle(id) {
  const response = await fetch("/api/vehicles/" + id);
  const vehicle = await response.json();
  if (!response.ok) { vehicleMessage.textContent = vehicle.error; return; }
  for (const [key, value] of Object.entries(vehicle)) {
    const field = vehicleForm.elements.namedItem(key);
    if (field && value !== null) field.value = value;
  }
  vehicleMessage.textContent = "Đã nạp thông tin vào biểu mẫu. Lưu bằng nút Cập nhật.";
  vehicleForm.querySelector("button[type=submit]").textContent = "Cập nhật phương tiện";
  vehicleForm.dataset.editId = id;
}

vehicleForm.addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(vehicleForm).entries());
  const id = vehicleForm.dataset.editId;
  const response = await fetch(id ? "/api/vehicles/" + id : "/api/vehicles", {
    method: id ? "PUT" : "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(data)
  });
  const result = await response.json();
  vehicleMessage.textContent = result.message || result.error;
  if (response.ok) { vehicleForm.reset(); delete vehicleForm.dataset.editId; vehicleForm.querySelector("button[type=submit]").textContent = "Thêm phương tiện"; await loadVehicles(); }
});

document.getElementById("odo-form").addEventListener("submit", async event => {
  event.preventDefault();
  const id = odoVehicle.value;
  const response = await fetch("/api/vehicles/" + id + "/odo", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify({new_odo: document.getElementById("new-odo").value, note: document.getElementById("odo-note").value})
  });
  const result = await response.json();
  vehicleMessage.textContent = result.message || result.error;
  if (response.ok) { event.target.reset(); await loadVehicles(); }
});

document.getElementById("status-filter").addEventListener("change", () => loadVehicles().catch(e => vehicleMessage.textContent = e.message));
loadVehicles().catch(e => vehicleMessage.textContent = e.message);
