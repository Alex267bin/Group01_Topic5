from flask import Blueprint, jsonify, request

from database.db import get_connection
from domain.models import SparePart

spare_parts_bp = Blueprint("spare_parts", __name__, url_prefix="/api/spare-parts")


def error(message, status=400):
    return jsonify({"error": message}), status


def validate(data):
    code = str(data.get("part_code", "")).strip()
    name = str(data.get("part_name", "")).strip()
    unit = str(data.get("unit", "piece")).strip() or "piece"
    try:
        price = float(data.get("unit_price", 0))
        quantity = int(data.get("quantity_in_stock", 0))
        minimum = int(data.get("min_quantity", 0))
    except (TypeError, ValueError):
        return None, "Đơn giá và số lượng phải là số hợp lệ."
    if not code or not name:
        return None, "Mã vật tư và tên vật tư là bắt buộc."
    if price < 0 or quantity < 0 or minimum < 0:
        return None, "Đơn giá và số lượng không được âm."
    return {"part_code": code, "part_name": name, "unit": unit,
            "unit_price": price, "quantity_in_stock": quantity, "min_quantity": minimum}, None


@spare_parts_bp.get("")
def list_spare_parts():
    keyword = request.args.get("q", "").strip()
    with get_connection() as db:
        if keyword:
            rows = db.execute(
                """SELECT * FROM spare_parts WHERE is_active = 1
                   AND (part_code LIKE ? OR part_name LIKE ?) ORDER BY part_name""",
                (f"%{keyword}%", f"%{keyword}%"),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM spare_parts WHERE is_active = 1 ORDER BY part_name"
            ).fetchall()
    return jsonify([SparePart.from_row(row).to_dict() for row in rows])


@spare_parts_bp.post("")
def create_spare_part():
    data, problem = validate(request.get_json(silent=True) or {})
    if problem:
        return error(problem)
    with get_connection() as db:
        try:
            cursor = db.execute(
                """INSERT INTO spare_parts
                   (part_code, part_name, unit, unit_price, quantity_in_stock, min_quantity)
                   VALUES (:part_code, :part_name, :unit, :unit_price, :quantity_in_stock, :min_quantity)""",
                data,
            )
        except Exception as exc:
            if "UNIQUE" in str(exc).upper():
                return error("Mã vật tư đã tồn tại.", 409)
            raise
        part_id = cursor.lastrowid
    return jsonify({"id": part_id, "message": "Đã thêm vật tư."}), 201


@spare_parts_bp.put("/<int:part_id>")
def update_spare_part(part_id):
    data, problem = validate(request.get_json(silent=True) or {})
    if problem:
        return error(problem)
    with get_connection() as db:
        exists = db.execute(
            "SELECT id FROM spare_parts WHERE id = ? AND is_active = 1", (part_id,)
        ).fetchone()
        if not exists:
            return error("Không tìm thấy vật tư.", 404)
        try:
            db.execute(
                """UPDATE spare_parts SET part_code=:part_code, part_name=:part_name,
                   unit=:unit, unit_price=:unit_price, quantity_in_stock=:quantity_in_stock,
                   min_quantity=:min_quantity, updated_at=CURRENT_TIMESTAMP WHERE id=:id""",
                {**data, "id": part_id},
            )
        except Exception as exc:
            if "UNIQUE" in str(exc).upper():
                return error("Mã vật tư đã tồn tại.", 409)
            raise
    return jsonify({"id": part_id, "message": "Đã cập nhật vật tư."})


@spare_parts_bp.delete("/<int:part_id>")
def deactivate_spare_part(part_id):
    with get_connection() as db:
        row = db.execute(
            "SELECT * FROM spare_parts WHERE id = ? AND is_active = 1", (part_id,)
        ).fetchone()
        if not row:
            return error("Không tìm thấy vật tư đang hoạt động.", 404)
        part = SparePart.from_row(row)
        part.deactivate()
        db.execute(
            "UPDATE spare_parts SET is_active = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (part.is_active, part_id),
        )
    return jsonify({"message": "Đã ngừng kinh doanh vật tư."})
