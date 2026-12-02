from flask import Blueprint, jsonify, request

from database.db import get_connection

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.get("/summary")
def summary():
    year = request.args.get("year")
    try:
        year_value = int(year) if year else None
        if year_value is not None and not 2000 <= year_value <= 2100:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Năm thống kê không hợp lệ."}), 400

    where = "WHERE status = 'COMPLETED'"
    params = []
    if year_value:
        where += " AND strftime('%Y', completed_at) = ?"
        params.append(str(year_value))

    with get_connection() as db:
        totals = db.execute(f"""
            SELECT COUNT(*) AS completed_orders,
                   COALESCE(SUM(total_cost), 0) AS total_cost,
                   COALESCE(AVG(total_cost), 0) AS average_cost
            FROM maintenance_orders {where}
        """, params).fetchone()
        vehicle_count = db.execute("SELECT COUNT(*) AS total FROM vehicles").fetchone()["total"]
        overdue = db.execute(
            "SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status='OVERDUE'"
        ).fetchone()["total"]
        due_soon = db.execute(
            "SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status='DUE_SOON'"
        ).fetchone()["total"]
    return jsonify({
        "completed_orders": totals["completed_orders"],
        "total_cost": totals["total_cost"],
        "average_cost": totals["average_cost"],
        "vehicle_count": vehicle_count,
        "overdue_vehicles": overdue,
        "due_soon_vehicles": due_soon,
        "year": year_value
    })


@reports_bp.get("/by-vehicle")
def by_vehicle():
    year = request.args.get("year")
    try:
        year_value = int(year) if year else None
        if year_value is not None and not 2000 <= year_value <= 2100:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Năm thống kê không hợp lệ."}), 400

    year_condition = "AND strftime('%Y', mo.completed_at) = ?" if year_value else ""
    params = [str(year_value)] if year_value else []
    with get_connection() as db:
        rows = db.execute(f"""
            SELECT v.id AS vehicle_id, v.vehicle_code, v.license_plate,
                   COUNT(mo.id) AS completed_orders,
                   COALESCE(SUM(mo.total_cost), 0) AS total_cost,
                   COALESCE(SUM((SELECT SUM(mi.labor_cost) FROM maintenance_items mi WHERE mi.order_id = mo.id)), 0) AS labor_cost,
                   COALESCE(SUM((SELECT SUM(mi.quantity * mi.unit_price) FROM maintenance_items mi WHERE mi.order_id = mo.id)), 0) AS material_cost
            FROM vehicles v
            LEFT JOIN maintenance_orders mo
              ON mo.vehicle_id = v.id AND mo.status = 'COMPLETED' {year_condition}
            GROUP BY v.id, v.vehicle_code, v.license_plate
            ORDER BY total_cost DESC, v.vehicle_code
        """, params).fetchall()
    return jsonify([dict(row) for row in rows])


@reports_bp.get("/by-period")
def by_period():
    period = request.args.get("period", "month")
    if period not in {"month", "year"}:
        return jsonify({"error": "period chỉ nhận month hoặc year."}), 400
    group_format = "%Y-%m" if period == "month" else "%Y"
    year = request.args.get("year")
    try:
        year_value = int(year) if year else None
        if year_value is not None and not 2000 <= year_value <= 2100:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Năm thống kê không hợp lệ."}), 400
    year_condition = " AND strftime('%Y', mo.completed_at) = ?" if year_value else ""
    params = [group_format, group_format]
    if year_value:
        params.append(str(year_value))
    with get_connection() as db:
        rows = db.execute(f"""
            SELECT strftime(?, mo.completed_at) AS period,
                   COUNT(DISTINCT mo.id) AS completed_orders,
                   COALESCE(SUM(mo.total_cost), 0) AS total_cost,
                   COALESCE(SUM((SELECT SUM(mi.labor_cost) FROM maintenance_items mi WHERE mi.order_id = mo.id)), 0) AS labor_cost,
                   COALESCE(SUM((SELECT SUM(mi.quantity * mi.unit_price) FROM maintenance_items mi WHERE mi.order_id = mo.id)), 0) AS material_cost
            FROM maintenance_orders mo
            WHERE mo.status = 'COMPLETED' AND mo.completed_at IS NOT NULL {year_condition}
            GROUP BY strftime(?, mo.completed_at)
            ORDER BY period
        """, (params[0], *params[2:], params[1])).fetchall()
    return jsonify([dict(row) for row in rows])


@reports_bp.get("/vehicle-history/<int:vehicle_id>")
def vehicle_history(vehicle_id):
    with get_connection() as db:
        vehicle = db.execute(
            "SELECT id, vehicle_code, license_plate FROM vehicles WHERE id = ?",
            (vehicle_id,)
        ).fetchone()
        if not vehicle:
            return jsonify({"error": "Không tìm thấy phương tiện."}), 404
        orders = db.execute("""
            SELECT id, order_code, title, status, opened_at, completed_at, total_cost
            FROM maintenance_orders
            WHERE vehicle_id = ?
            ORDER BY COALESCE(completed_at, opened_at) DESC
        """, (vehicle_id,)).fetchall()
        incidents = db.execute("""
            SELECT incident_code, title, severity, status, reported_at, resolved_at
            FROM incident_reports WHERE vehicle_id = ?
            ORDER BY reported_at DESC
        """, (vehicle_id,)).fetchall()
    return jsonify({
        "vehicle": dict(vehicle),
        "maintenance_history": [dict(row) for row in orders],
        "incident_history": [dict(row) for row in incidents]
    })
