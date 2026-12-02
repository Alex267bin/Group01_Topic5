async function loadDashboard() {
  const error = document.getElementById("error-message");
  error.textContent = "";

  try {
    const response = await fetch("/api/dashboard");
    if (!response.ok) throw new Error("Không thể tải dữ liệu tổng quan.");

    const data = await response.json();
    document.getElementById("vehicles").textContent = data.vehicles;
    document.getElementById("due-soon").textContent = data.due_soon;
    document.getElementById("overdue").textContent = data.overdue;
    document.getElementById("incidents").textContent = data.open_incidents;
    document.getElementById("orders").textContent = data.active_orders;
  } catch (exception) {
    error.textContent = exception.message || "Đã xảy ra lỗi khi tải dữ liệu.";
  }
}

document.getElementById("refresh-button").addEventListener("click", loadDashboard);
loadDashboard();
