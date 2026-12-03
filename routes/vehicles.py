from flask import Blueprint, jsonify, request

from database.db import get_connection
from domain.models import Vehicle
from services.maintenance import refresh_vehicle_maintenance_status

vehicles_bp = Blueprint("vehicles", __name__, url_prefix="/api/vehicles")
VEHICLE_STATUSES = {"AVAILABLE", "MAINTENANCE", "INACTIVE"}


def fail(message, status=400):
    return jsonify({"error": message}), status


def clean_text(value, field, required=False):
    if value is None:
        value = ""
    value = str(value).strip()
    if required and not value:
        raise ValueError(field + " không được để trống.")
    return value or None


def parse_year(value):
    if value in (None, ""):
        return None
    year = int(value)
    if year < 1900 or year > 2100:
        raise ValueError("Năm sản xuất không hợp lệ.")
    return year


def vehicle_payload(data):
    if not isinstance(data, dict):
        raise ValueError("Dữ liệu phải là JSON object.")
    vehicle_code = clean_text(data.get("vehicle_code"), "Mã phương tiện", True)
    license_plate = clean_text(data.get("license_plate"), "Biển số xe", True)
    vehicle_type = clean_text(data.get("vehicle_type"), "Loại phương tiện", True)
    vehicle_status = str(data.get("vehicle_status", "AVAILABLE")).upper()
    if vehicle_status not in VEHICLE_STATUSES:
        raise ValueError("Trạng thái phương tiện không hợp lệ.")
    raw_odo = data.get("current_odo", 0)
    current_odo = int(raw_odo)
    if str(raw_odo).strip() != str(current_odo) or current_odo < 0:
        raise ValueError("ODO phải là số nguyên không âm.")
    return {
        "vehicle_code": vehicle_code,
        "license_plate": license_plate,
        "vehicle_type": vehicle_type,
        "brand": clean_text(data.get("brand"), "Hãng xe"),
        "model": clean_text(data.get("model"), "Dòng xe"),
        "manufacture_year": parse_year(data.get("manufacture_year")),
        "current_odo": current_odo,
        "vehicle_status": vehicle_status,
        "notes": clean_text(data.get("notes"), "Ghi chú"),
    }


@vehicles_bp.get("")
def list_vehicles():
    status = request.args.get("status")
    maintenance_status = request.args.get("maintenance_status")
    query = "SELECT * FROM vehicles WHERE 1=1"
    params = []
    if status:
        if status not in VEHICLE_STATUSES:
            return fail("Bộ lọc trạng thái phương tiện không hợp lệ.")
        query += " AND vehicle_status = ?"
        params.append(status)
    if maintenance_status:
        if maintenance_status not in {"AVAILABLE", "DUE_SOON", "OVERDUE"}:
            return fail("Bộ lọc hạn bảo trì không hợp lệ.")
        query += " AND maintenance_status = ?"
        params.append(maintenance_status)
    query += " ORDER BY vehicle_code"
    with get_connection() as db:
        rows = [Vehicle.from_row(row).to_dict() for row in db.execute(query, params).fetchall()]
    return jsonify(rows)


@vehicles_bp.post("")
def create_vehicle():
    data = request.get_json(silent=True)
    try:
        item = vehicle_payload(data)
    except (TypeError, ValueError) as exc:
        return fail(str(exc))
    with get_connection() as db:
        try:
            cursor = db.execute("""
                INSERT INTO vehicles
                (vehicle_code, license_plate, vehicle_type, brand, model, manufacture_year,
                 current_odo, vehicle_status, notes)
                VALUES (:vehicle_code, :license_plate, :vehicle_type, :brand, :model,
                        :manufacture_year, :current_odo, :vehicle_status, :notes)
            """, item)
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                return fail("Mã phương tiện hoặc biển số đã tồn tại.", 409)
            raise
        vehicle_id = cursor.lastrowid
        db.execute("""
            INSERT INTO odo_history (vehicle_id, previous_odo, new_odo, note)
            VALUES (?, 0, ?, 'Khởi tạo phương tiện')
        """, (vehicle_id, item["current_odo"]))
        refresh_vehicle_maintenance_status(db, vehicle_id)
    return jsonify({"id": vehicle_id, "message": "Đã thêm phương tiện."}), 201


@vehicles_bp.get("/<int:vehicle_id>")
def get_vehicle(vehicle_id):
    with get_connection() as db:
        row = db.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not row:
            return fail("Không tìm thấy phương tiện.", 404)
        schedules = db.execute("""
            SELECT * FROM maintenance_schedules WHERE vehicle_id = ? ORDER BY id
        """, (vehicle_id,)).fetchall()
    result = Vehicle.from_row(row).to_dict()
    result["maintenance_schedules"] = [dict(item) for item in schedules]
    return jsonify(result)


@vehicles_bp.put("/<int:vehicle_id>")
def update_vehicle(vehicle_id):
    data = request.get_json(silent=True)
    try:
        item = vehicle_payload(data)
    except (TypeError, ValueError) as exc:
        return fail(str(exc))
    with get_connection() as db:
        existing = db.execute(
            "SELECT id, current_odo FROM vehicles WHERE id = ?", (vehicle_id,)
        ).fetchone()
        if not existing:
            return fail("Không tìm thấy phương tiện.", 404)
        if item["current_odo"] != existing["current_odo"]:
            return fail("Không cập nhật ODO qua biểu mẫu chỉnh sửa. Hãy dùng chức năng cập nhật ODO để lưu lịch sử.", 400)
        try:
            db.execute("""
                UPDATE vehicles SET vehicle_code=:vehicle_code, license_plate=:license_plate,
                    vehicle_type=:vehicle_type, brand=:brand, model=:model,
                    manufacture_year=:manufacture_year, current_odo=:current_odo,
                    vehicle_status=:vehicle_status, notes=:notes, updated_at=CURRENT_TIMESTAMP
                WHERE id=:id
            """, {**item, "id": vehicle_id})
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                return fail("Mã phương tiện hoặc biển số đã tồn tại.", 409)
            raise
        refresh_vehicle_maintenance_status(db, vehicle_id)
    return jsonify({"message": "Đã cập nhật phương tiện."})


@vehicles_bp.post("/<int:vehicle_id>/odo")
def update_odo(vehicle_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return fail("Dữ liệu phải là JSON object.")
    try:
        raw_odo = data.get("new_odo")
        new_odo = int(raw_odo)
        if str(raw_odo).strip() != str(new_odo) or new_odo < 0:
            raise ValueError()
    except (TypeError, ValueError):
        return fail("ODO mới phải là số nguyên không âm.")
    note = clean_text(data.get("note"), "Ghi chú")
    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        vehicle = db.execute(
            "SELECT current_odo FROM vehicles WHERE id = ?", (vehicle_id,)
        ).fetchone()
        if not vehicle:
            return fail("Không tìm thấy phương tiện.", 404)
        previous = vehicle["current_odo"]
        vehicle_model = Vehicle(current_odo=previous)
        try:
            vehicle_model.update_odometer(new_odo)
        except ValueError as exc:
            return fail(str(exc))
        db.execute(
            "UPDATE vehicles SET current_odo = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_odo, vehicle_id)
        )
        db.execute("""
            INSERT INTO odo_history (vehicle_id, previous_odo, new_odo, note)
            VALUES (?, ?, ?, ?)
        """, (vehicle_id, previous, new_odo, note))
        status = refresh_vehicle_maintenance_status(db, vehicle_id)
    return jsonify({
        "vehicle_id": vehicle_id, "previous_odo": previous,
        "new_odo": new_odo, "maintenance_status": status,
        "message": "Đã cập nhật ODO và kiểm tra hạn bảo trì."
    })


@vehicles_bp.get("/<int:vehicle_id>/odo-history")
def odo_history(vehicle_id):
    with get_connection() as db:
        if not db.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone():
            return fail("Không tìm thấy phương tiện.", 404)
        rows = db.execute("""
            SELECT * FROM odo_history WHERE vehicle_id = ?
            ORDER BY recorded_at DESC, id DESC
        """, (vehicle_id,)).fetchall()
    return jsonify([dict(row) for row in rows])


@vehicles_bp.get("/<int:vehicle_id>/schedules")
def list_schedules(vehicle_id):
    with get_connection() as db:
        if not db.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone():
            return fail("Không tìm thấy phương tiện.", 404)
        rows = db.execute("""
            SELECT * FROM maintenance_schedules WHERE vehicle_id = ? ORDER BY id
        """, (vehicle_id,)).fetchall()
    return jsonify([dict(row) for row in rows])


@vehicles_bp.post("/<int:vehicle_id>/schedules")
def create_schedule(vehicle_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return fail("Dữ liệu phải là JSON object.")
    name = str(data.get("schedule_name", "")).strip()
    if not name:
        return fail("Tên lịch bảo trì không được để trống.")
    try:
        interval_odo = int(data["interval_odo"]) if data.get("interval_odo") not in (None, "") else None
        interval_days = int(data["interval_days"]) if data.get("interval_days") not in (None, "") else None
        next_due_odo = int(data["next_due_odo"]) if data.get("next_due_odo") not in (None, "") else None
        warning_odo = int(data.get("warning_before_odo", 500))
        warning_days = int(data.get("warning_before_days", 15))
        if any(value is not None and value <= 0 for value in (interval_odo, interval_days)):
            raise ValueError()
        if any(value is not None and value < 0 for value in (next_due_odo, warning_odo, warning_days)):
            raise ValueError()
        if interval_odo is None and interval_days is None:
            return fail("Cần khai báo chu kỳ theo ODO hoặc số ngày.")
    except (TypeError, ValueError):
        return fail("Thông số chu kỳ và cảnh báo không hợp lệ.")
    next_due_date = data.get("next_due_date") or None
    if next_due_date:
        from datetime import date
        try:
            date.fromisoformat(next_due_date)
        except (TypeError, ValueError):
            return fail("Ngày đến hạn phải theo định dạng YYYY-MM-DD.")
    with get_connection() as db:
        if not db.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone():
            return fail("Không tìm thấy phương tiện.", 404)
        cursor = db.execute("""
            INSERT INTO maintenance_schedules
            (vehicle_id, schedule_name, interval_odo, interval_days, next_due_odo,
             next_due_date, warning_before_odo, warning_before_days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (vehicle_id, name, interval_odo, interval_days, next_due_odo,
              next_due_date, warning_odo, warning_days))
        refresh_vehicle_maintenance_status(db, vehicle_id)
    return jsonify({"id": cursor.lastrowid, "message": "Đã tạo lịch bảo trì."}), 201
