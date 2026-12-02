const api = "/api/maintenance-orders";
let options = { vehicles: [], spare_parts: [] };

function money(value) {
  return new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND", maximumFractionDigits: 0 }).format(value || 0);
}
function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char];
  });
}
async function request(url, config) {
  config = config || {};
  config.headers = Object.assign({ "Content-Type": "application/json" }, config.headers || {});
  const response = await fetch(url, config);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Yêu cầu không thành công.");
  return data;
}
function addItemRow() {
  const row = document.createElement("div");
  row.className = "item-row";
  row.innerHTML =
    '<label>Hạng mục<input class="item-name" required placeholder="Ví dụ: Thay lọc dầu"></label>' +
    '<label>Vật tư<select class="item-part"><option value="">Không dùng vật tư</option>' +
    options.spare_parts.map(function (p) {
      return '<option value="' + p.id + '">' + esc(p.part_code) + " - " + esc(p.part_name) + " (tồn: " + p.quantity_in_stock + ")</option>";
    }).join("") + '</select></label>' +
    '<label>Số lượng<input class="item-quantity" type="number" min="0" value="0"></label>' +
    '<label>Chi phí công (VNĐ)<input class="item-labor" type="number" min="0" step="1000" value="0"></label>' +
    '<button type="button" class="danger-button remove-item">Xóa</button>';
  row.querySelector(".remove-item").addEventListener("click", function () { row.remove(); });
  document.getElementById("item-list").appendChild(row);
}
async function loadOptions() {
  options = await request(api + "/options");
  document.getElementById("vehicle-id").innerHTML = '<option value="">-- Chọn phương tiện --</option>' +
    options.vehicles.map(function (v) {
      return '<option value="' + v.id + '">' + esc(v.vehicle_code) + " - " + esc(v.license_plate) + "</option>";
    }).join("");
  addItemRow();
}
async function loadOrders() {
  const status = document.getElementById("status-filter").value;
  const rows = await request(status ? api + "?status=" + encodeURIComponent(status) : api);
  const body = document.getElementById("orders-body");
  if (!rows.length) {
    body.innerHTML = '<tr><td colspan="7">Chưa có phiếu bảo trì.</td></tr>';
    return;
  }
  body.innerHTML = rows.map(function (order) {
    const items = order.items.map(function (item) {
      return esc(item.item_name) + (item.part_name ? " — " + esc(item.part_name) + " × " + item.quantity : "");
    }).join("<br>") || "—";
    let actions = "";
    if (order.status === "PENDING") {
      actions = '<button data-id="' + order.id + '" data-status="IN_PROGRESS">Duyệt / bắt đầu</button>' +
        '<button class="danger-button" data-id="' + order.id + '" data-status="CANCELLED">Hủy</button>';
    }
    if (order.status === "IN_PROGRESS") {
      actions = '<button data-id="' + order.id + '" data-status="COMPLETED">Hoàn thành</button>' +
        '<button class="danger-button" data-id="' + order.id + '" data-status="CANCELLED">Hủy</button>';
    }
    return '<tr><td><strong>' + esc(order.order_code) + '</strong><br><small>' + esc(order.opened_at) +
      '</small></td><td>' + esc(order.vehicle_code) + '<br><small>' + esc(order.license_plate) +
      '</small></td><td>' + esc(order.title) + '<br><small>' + esc(order.description) +
      '</small></td><td>' + items + '</td><td>' + money(order.total_cost) +
      '</td><td><span class="status status-' + order.status.toLowerCase() + '">' + order.status +
      '</span></td><td><div class="actions">' + (actions || "—") + '</div></td></tr>';
  }).join("");
  body.querySelectorAll("button[data-status]").forEach(function (button) {
    button.addEventListener("click", async function () {
      if (!confirm("Xác nhận chuyển phiếu sang " + button.dataset.status + "?")) return;
      try {
        await request(api + "/" + button.dataset.id + "/status", {
          method: "PATCH", body: JSON.stringify({ status: button.dataset.status })
        });
        await refresh();
      } catch (error) { alert(error.message); }
    });
  });
}
async function loadAlerts() {
  const rows = await request("/api/maintenance-alerts");
  const body = document.getElementById("alerts-body");
  body.innerHTML = rows.length ? rows.map(function (row) {
    const alertName = row.alert_status === "OVERDUE" ? "Quá hạn" : "Sắp đến hạn";
    return '<tr><td>' + esc(row.vehicle_code) + '<br><small>' + esc(row.license_plate) +
      '</small></td><td>' + esc(row.schedule_name) + '</td><td>' +
      Number(row.current_odo).toLocaleString("vi-VN") + '</td><td>' +
      (row.next_due_odo == null ? "—" : row.next_due_odo) + '</td><td>' +
      esc(row.next_due_date || "—") + '</td><td><span class="status status-' +
      row.alert_status.toLowerCase() + '">' + alertName + '</span></td></tr>';
  }).join("") : '<tr><td colspan="6">Không có phương tiện sắp đến hạn hoặc quá hạn.</td></tr>';
}
async function refresh() {
  try {
    await Promise.all([loadOrders(), loadAlerts()]);
  } catch (error) {
    document.getElementById("form-message").textContent = error.message;
  }
}
document.getElementById("add-item").addEventListener("click", addItemRow);
document.getElementById("reload-orders").addEventListener("click", refresh);
document.getElementById("status-filter").addEventListener("change", loadOrders);
document.getElementById("order-form").addEventListener("submit", async function (event) {
  event.preventDefault();
  const message = document.getElementById("form-message");
  const items = Array.from(document.querySelectorAll(".item-row")).map(function (row) {
    return {
      item_name: row.querySelector(".item-name").value.trim(),
      part_id: row.querySelector(".item-part").value || null,
      quantity: Number(row.querySelector(".item-quantity").value || 0),
      labor_cost: Number(row.querySelector(".item-labor").value || 0)
    };
  });
  try {
    const result = await request(api, {
      method: "POST",
      body: JSON.stringify({
        vehicle_id: Number(document.getElementById("vehicle-id").value),
        title: document.getElementById("order-title").value.trim(),
        description: document.getElementById("order-description").value.trim(),
        items: items
      })
    });
    message.textContent = "Đã tạo " + result.order_code + ". Phiếu đang chờ duyệt.";
    event.target.reset();
    document.getElementById("item-list").innerHTML = "";
    addItemRow();
    await refresh();
  } catch (error) {
    message.textContent = error.message;
  }
});
loadOptions().then(refresh).catch(function (error) {
  document.getElementById("form-message").textContent = error.message;
});