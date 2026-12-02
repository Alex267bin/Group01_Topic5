const partRows = document.getElementById("part-rows");
const partMessage = document.getElementById("part-message");
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money = value => Number(value).toLocaleString("vi-VN");
async function loadParts() {
  const q = document.getElementById("part-search").value;
  const response = await fetch("/api/spare-parts?q=" + encodeURIComponent(q));
  const rows = await response.json();
  partRows.innerHTML = rows.map(part => `<tr><td>${escapeHtml(part.part_code)}</td><td>${escapeHtml(part.part_name)}</td><td>${escapeHtml(part.unit)}</td><td>${money(part.unit_price)}</td><td>${part.quantity_in_stock} ${part.quantity_in_stock <= part.min_quantity ? '<span class="low-stock">Sắp hết</span>' : ''}</td><td><button class="secondary" data-action="edit" data-id="${part.id}" data-code="${escapeHtml(part.part_code)}" data-name="${escapeHtml(part.part_name)}" data-unit="${escapeHtml(part.unit)}" data-price="${part.unit_price}" data-quantity="${part.quantity_in_stock}" data-minimum="${part.min_quantity}">Sửa</button><button class="danger-button" data-action="deactivate" data-id="${part.id}">Ngừng sử dụng</button></td></tr>`).join("") || '<tr><td colspan="6">Chưa có vật tư.</td></tr>';
}
document.getElementById("part-form").addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget));
  for (const key of ["unit_price","quantity_in_stock","min_quantity"]) data[key] = Number(data[key]);
  const response = await fetch("/api/spare-parts", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const result = await response.json();
  partMessage.textContent = response.ok ? "Đã thêm vật tư." : result.error;
  if (response.ok) { event.currentTarget.reset(); loadParts(); }
});
partRows.addEventListener("click", async event => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  if (button.dataset.action === "edit") {
    const part = button.dataset;
    const part_name = prompt("Tên vật tư:", part.name);
    if (part_name === null) return;
    const unit_price = prompt("Đơn giá (VNĐ):", part.price);
    if (unit_price === null) return;
    const quantity_in_stock = prompt("Số lượng tồn:", part.quantity);
    if (quantity_in_stock === null) return;
    const min_quantity = prompt("Tồn kho tối thiểu:", part.minimum);
    if (min_quantity === null) return;
    const response = await fetch("/api/spare-parts/" + part.id, {
      method:"PUT", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({part_code:part.code, part_name, unit:part.unit,
        unit_price:Number(unit_price), quantity_in_stock:Number(quantity_in_stock),
        min_quantity:Number(min_quantity)})
    });
    const result = await response.json();
    partMessage.textContent = response.ok ? result.message : result.error;
    loadParts();
    return;
  }
  if (!confirm("Ngừng sử dụng vật tư này?")) return;
  const response = await fetch("/api/spare-parts/" + button.dataset.id, {method:"DELETE"});
  const result = await response.json();
  partMessage.textContent = response.ok ? result.message : result.error;
  loadParts();
});
document.getElementById("part-search").addEventListener("input", loadParts);
loadParts();