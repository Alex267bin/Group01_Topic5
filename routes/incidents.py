from datetime import datetime
from flask import Blueprint, jsonify, request

from database.db import get_connection
from domain.models import Incident

incidents_bp = Blueprint("incidents", __name__, url_prefix="/api/incidents")
VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
TRANSITIONS = {"OPEN": "PROCESSING", "PROCESSING": "RESOLVED"}


def error(message, status=400):
    return jsonify({"error": message}), status


@incidents_bp.get("")
def list_incidents():
    status = request.args.get("status")
    query = """
        SELECT i.*, v.vehicle_code, v.license_plate
        FROM incident_reports i
        JOIN vehicles v ON v.id = i.vehicle_id
    """
    params = []
    if status:
        if status not in {"OPEN", "PROCESSING", "RESOLVED"}:
            return error("Trạng thái sự cố không hợp lệ.")
        query += " WHERE i.status = ?"
        params.append(status)
    query += " ORDER BY i.reported_at DESC, i.id DESC"
    with get_connection() as db:
        rows = db.execute(query, params).fetchall()
        result = []
        for row in rows:
            item = Incident.from_row(row).to_dict()
            item["vehicle_code"] = row["vehicle_code"]
            item["license_plate"] = row["license_plate"]
            result.append(item)
        for item in result:
            order = db.execute(
                "SELECT id, order_code, status FROM maintenance_orders WHERE incident_id = ? ORDER BY id DESC LIMIT 1",
                (item["id"],),
            ).fetchone()
            item["maintenance_order"] = dict(order) if order else None
    return jsonify(result)


@incidents_bp.post("")
def create_incident():
    data = request.get_json(silent=True) or {}
    vehicle_id = data.get("vehicle_id")
    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    severity = str(data.get("severity", "MEDIUM")).upper()
    if not vehicle_id or not title or not description:
        return error("Cần nhập phương tiện, tiêu đề và mô tả sự cố.")
    if severity not in VALID_SEVERITIES:
        return error("Mức độ nghiêm trọng không hợp lệ.")
    with get_connection() as db:
        vehicle = db.execute("SELECT id FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not vehicle:
            return error("Không tìm thấy phương tiện.", 404)
        cursor = db.execute(
            """INSERT INTO incident_reports
               (incident_code, vehicle_id, title, description, severity, status)
               VALUES (?, ?, ?, ?, ?, 'OPEN')""",
            (f"INC-{datetime.now():%Y%m%d%H%M%S%f}", vehicle_id, title, description, severity),
        )
        incident_id = cursor.lastrowid
    return jsonify({"id": incident_id, "status": "OPEN", "message": "Đã tạo báo cáo sự cố."}), 201


@incidents_bp.patch("/<int:incident_id>/status")
def update_incident_status(incident_id):
    data = request.get_json(silent=True) or {}
    target = str(data.get("status", "")).upper()
    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        incident = db.execute(
            "SELECT id, status FROM incident_reports WHERE id = ?", (incident_id,)
        ).fetchone()
        if not incident:
            return error("Không tìm thấy báo cáo sự cố.", 404)
        incident_model = Incident.from_row(incident)
        try:
            incident_model.transition_to(target)
        except ValueError as exc:
            return error(str(exc))
        resolved_at = datetime.now().isoformat(timespec="seconds") if target == "RESOLVED" else None
        db.execute(
            "UPDATE incident_reports SET status = ?, resolved_at = ? WHERE id = ?",
            (target, resolved_at, incident_id),
        )
    return jsonify({"id": incident_id, "status": target, "message": "Đã cập nhật trạng thái."})


@incidents_bp.post("/<int:incident_id>/maintenance-order")
def create_order_from_incident(incident_id):
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    if not title:
        return error("Cần nhập tiêu đề phiếu bảo trì.")
    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        incident = db.execute(
            "SELECT id, vehicle_id, status FROM incident_reports WHERE id = ?", (incident_id,)
        ).fetchone()
        if not incident:
            return error("Không tìm thấy báo cáo sự cố.", 404)
        if incident["status"] == "RESOLVED":
            return error("Không thể tạo phiếu bảo trì từ sự cố đã hoàn tất.")
        existing = db.execute(
            "SELECT id, order_code FROM maintenance_orders WHERE incident_id = ? LIMIT 1",
            (incident_id,),
        ).fetchone()
        if existing:
            return error(f"Sự cố đã liên kết với phiếu {existing['order_code']}.", 409)
        code = f"WO-{datetime.now():%Y%m%d%H%M%S%f}"
        cursor = db.execute(
            """INSERT INTO maintenance_orders
               (order_code, vehicle_id, incident_id, title, description, status)
               VALUES (?, ?, ?, ?, ?, 'PENDING')""",
            (code, incident["vehicle_id"], incident_id, title, description),
        )
        order_id = cursor.lastrowid
    return jsonify({"id": order_id, "order_code": code, "status": "PENDING"}), 201
