import math
from datetime import datetime
from flask import Blueprint, jsonify, request

from database.db import get_connection
from domain.models import MaintenanceOrder, MaintenanceOrderItem, SparePart
from services.maintenance import complete_vehicle_schedules

maintenance_orders_bp = Blueprint("maintenance_orders", __name__, url_prefix="/api/maintenance-orders")
VALID_STATUSES = {"PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED"}


def error(message, status=400):
    return jsonify({"error": message}), status


def parse_non_negative_number(value, field_name):
    if isinstance(value, bool):
        raise ValueError(field_name + " phải là số hợp lệ.")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(field_name + " phải là số hữu hạn và không âm.")
    return number


def parse_non_negative_integer(value, field_name):
    if isinstance(value, bool):
        raise ValueError(field_name + " phải là số nguyên không âm.")
    number = float(value)
    if not math.isfinite(number) or number < 0 or not number.is_integer():
        raise ValueError(field_name + " phải là số nguyên không âm.")
    return int(number)


@maintenance_orders_bp.get("")
def list_orders():
    status = request.args.get("status")
    query = """
        SELECT mo.*, v.vehicle_code, v.license_plate, u.full_name AS creator_name
        FROM maintenance_orders mo
        JOIN vehicles v ON v.id = mo.vehicle_id
        LEFT JOIN users u ON u.id = mo.created_by
    """
    params = []
    if status:
        if status not in VALID_STATUSES:
            return error("Trạng thái phiếu bảo trì không hợp lệ.")
        query += " WHERE mo.status = ?"
        params.append(status)
    query += " ORDER BY mo.opened_at DESC, mo.id DESC"
    with get_connection() as db:
        order_rows = db.execute(query, params).fetchall()
        orders = []
        for row in order_rows:
            order = MaintenanceOrder.from_row(row).to_dict()
            order["vehicle_code"] = row["vehicle_code"]
            order["license_plate"] = row["license_plate"]
            order["creator_name"] = row["creator_name"]
            orders.append(order)
        for order in orders:
            rows = db.execute("""
                SELECT mi.*, sp.part_code, sp.part_name
                FROM maintenance_items mi
                LEFT JOIN spare_parts sp ON sp.id = mi.part_id
                WHERE mi.order_id = ? ORDER BY mi.id
            """, (order["id"],)).fetchall()
            order_items = []
            for row in rows:
                item = MaintenanceOrderItem.from_row(row).to_dict()
                item["part_code"] = row["part_code"]
                item["part_name"] = row["part_name"]
                order_items.append(item)
            order["items"] = order_items
    return jsonify(orders)


@maintenance_orders_bp.get("/options")
def order_options():
    with get_connection() as db:
        vehicles = [dict(row) for row in db.execute(
            "SELECT id, vehicle_code, license_plate FROM vehicles ORDER BY vehicle_code"
        ).fetchall()]
        parts = [dict(row) for row in db.execute(
            "SELECT id, part_code, part_name, unit, unit_price, quantity_in_stock FROM spare_parts WHERE is_active = 1 ORDER BY part_name"
        ).fetchall()]
    return jsonify({"vehicles": vehicles, "spare_parts": parts})


@maintenance_orders_bp.post("")
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Dữ liệu gửi lên phải là JSON object.")
    try:
        vehicle_id = parse_non_negative_integer(data.get("vehicle_id"), "Mã phương tiện")
        if vehicle_id == 0:
            return error("Cần chọn phương tiện hợp lệ.")
    except (TypeError, ValueError):
        return error("Cần chọn phương tiện hợp lệ.")

    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    raw_items = data.get("items")
    if not title:
        return error("Cần nhập tiêu đề phiếu.")
    if not isinstance(raw_items, list) or not raw_items:
        return error("Phiếu bảo trì phải có ít nhất một hạng mục.")

    normalized = []
    for index, raw in enumerate(raw_items, start=1):
        if not isinstance(raw, dict):
            return error("Hạng mục số " + str(index) + " không hợp lệ.")
        try:
            labor = parse_non_negative_number(raw.get("labor_cost", 0), "Chi phí công")
            quantity = parse_non_negative_integer(raw.get("quantity", 0), "Số lượng vật tư")
            part_value = raw.get("part_id")
            part_id = None if part_value in (None, "") else parse_non_negative_integer(part_value, "Mã vật tư")
            if part_id == 0:
                raise ValueError("Mã vật tư không hợp lệ.")
        except (TypeError, ValueError, OverflowError) as exc:
            return error(str(exc))
        item_name = str(raw.get("item_name", "")).strip()
        if not item_name:
            return error("Hạng mục số " + str(index) + " cần có tên.")
        if part_id is None and quantity > 0:
            return error("Phải chọn vật tư nếu nhập số lượng sử dụng.")
        normalized.append({
            "item_name": item_name, "labor_cost": labor,
            "quantity": quantity, "part_id": part_id
        })

    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone():
            return error("Không tìm thấy phương tiện.", 404)

        part_prices = {}
        for item in normalized:
            if item["part_id"] is not None and item["part_id"] not in part_prices:
                part = db.execute(
                    "SELECT id, unit_price, is_active FROM spare_parts WHERE id = ?",
                    (item["part_id"],)
                ).fetchone()
                if not part or not part["is_active"]:
                    return error("Vật tư không tồn tại hoặc đã ngừng sử dụng.", 404)
                part_prices[item["part_id"]] = float(part["unit_price"])

        code = "WO-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        cursor = db.execute("""
            INSERT INTO maintenance_orders (order_code, vehicle_id, title, description, status)
            VALUES (?, ?, ?, ?, 'PENDING')
        """, (code, vehicle_id, title, description))
        order_id = cursor.lastrowid
        total = 0.0
        for item in normalized:
            unit_price = part_prices.get(item["part_id"], 0.0)
            line_total = MaintenanceOrderItem(
                labor_cost=item["labor_cost"], quantity=item["quantity"], unit_price=unit_price
            ).calculate_line_total()
            total += line_total
            db.execute("""
                INSERT INTO maintenance_items
                (order_id, item_name, labor_cost, part_id, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (order_id, item["item_name"], item["labor_cost"], item["part_id"],
                  item["quantity"], unit_price, line_total))
        db.execute("UPDATE maintenance_orders SET total_cost = ? WHERE id = ?", (total, order_id))
    return jsonify({
        "id": order_id, "order_code": code, "status": "PENDING",
        "total_cost": total, "message": "Đã tạo phiếu bảo trì ở trạng thái chờ duyệt."
    }), 201


@maintenance_orders_bp.patch("/<int:order_id>/status")
def update_order_status(order_id):
    data = request.get_json(silent=True) or {}
    target = str(data.get("status", "")).upper()
    if target not in VALID_STATUSES:
        return error("Trạng thái đích không hợp lệ.")

    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        order = db.execute(
            "SELECT id, status FROM maintenance_orders WHERE id = ?", (order_id,)
        ).fetchone()
        if not order:
            return error("Không tìm thấy phiếu bảo trì.", 404)
        order_model = MaintenanceOrder.from_row(order)
        current = order_model.status
        try:
            order_model.transition_to(target)
        except ValueError as exc:
            return error(str(exc))

        items = db.execute("""
            SELECT part_id, SUM(quantity) AS quantity
            FROM maintenance_items
            WHERE order_id = ? AND part_id IS NOT NULL
            GROUP BY part_id
        """, (order_id,)).fetchall()

        if target == "IN_PROGRESS":
            for item in items:
                stock = db.execute(
                    "SELECT * FROM spare_parts WHERE id = ? AND is_active = 1",
                    (item["part_id"],)
                ).fetchone()
                if not stock:
                    return error("Một vật tư trong phiếu không còn khả dụng.")
                part = SparePart.from_row(stock)
                if part.quantity_in_stock < item["quantity"]:
                    return error("Không đủ tồn kho vật tư: " + str(part.part_name) + ".", 409)
            for item in items:
                stock = db.execute(
                    "SELECT * FROM spare_parts WHERE id = ?", (item["part_id"],)
                ).fetchone()
                part = SparePart.from_row(stock)
                part.adjust_stock(-item["quantity"])
                db.execute(
                    "UPDATE spare_parts SET quantity_in_stock = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (part.quantity_in_stock, item["part_id"])
                )

        if target == "CANCELLED" and current == "IN_PROGRESS":
            for item in items:
                stock = db.execute(
                    "SELECT * FROM spare_parts WHERE id = ?", (item["part_id"],)
                ).fetchone()
                part = SparePart.from_row(stock)
                part.adjust_stock(item["quantity"])
                db.execute(
                    "UPDATE spare_parts SET quantity_in_stock = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (part.quantity_in_stock, item["part_id"])
                )

        started_at = datetime.now().isoformat(timespec="seconds") if target == "IN_PROGRESS" else None
        completed_at = datetime.now().isoformat(timespec="seconds") if target == "COMPLETED" else None

        if target == "COMPLETED":
            # Recalculate the amount from persisted line items before finalizing.
            total_cost = db.execute(
                "SELECT COALESCE(SUM(line_total), 0) AS total FROM maintenance_items WHERE order_id = ?",
                (order_id,)
            ).fetchone()["total"]
            db.execute("UPDATE maintenance_orders SET total_cost = ? WHERE id = ?", (total_cost, order_id))
            vehicle_id = db.execute(
                "SELECT vehicle_id FROM maintenance_orders WHERE id = ?", (order_id,)
            ).fetchone()["vehicle_id"]
            schedule_updates = complete_vehicle_schedules(db, vehicle_id)

        db.execute("""
            UPDATE maintenance_orders
            SET status = ?, started_at = COALESCE(?, started_at),
                completed_at = COALESCE(?, completed_at)
            WHERE id = ?
        """, (target, started_at, completed_at, order_id))

        vehicle_id = db.execute(
            "SELECT vehicle_id FROM maintenance_orders WHERE id = ?", (order_id,)
        ).fetchone()["vehicle_id"]
        if target == "IN_PROGRESS":
            db.execute(
                "UPDATE vehicles SET vehicle_status = 'MAINTENANCE', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (vehicle_id,)
            )
        elif target == "CANCELLED" and current == "IN_PROGRESS":
            db.execute(
                "UPDATE vehicles SET vehicle_status = 'AVAILABLE', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (vehicle_id,)
            )
    return jsonify({
        "id": order_id, "status": target,
        "message": "Đã cập nhật trạng thái phiếu bảo trì.",
        "schedule_updates": schedule_updates if target == "COMPLETED" else []
    })