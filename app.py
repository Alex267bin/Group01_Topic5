from flask import Flask, jsonify, render_template

from database.db import get_connection, init_db
from routes.incidents import incidents_bp
from routes.spare_parts import spare_parts_bp
from routes.maintenance_orders import maintenance_orders_bp
from routes.vehicles import vehicles_bp
from routes.reports import reports_bp

app = Flask(__name__)
app.register_blueprint(incidents_bp)
app.register_blueprint(spare_parts_bp)
app.register_blueprint(maintenance_orders_bp)
app.register_blueprint(vehicles_bp)
app.register_blueprint(reports_bp)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/incidents")
def incidents_page():
    return render_template("incidents.html")


@app.get("/spare-parts")
def spare_parts_page():
    return render_template("spare_parts.html")


@app.get("/maintenance-orders")
def maintenance_orders_page():
    return render_template("maintenance_orders.html")


@app.get("/vehicles")
def vehicles_page():
    return render_template("vehicles.html")


@app.get("/reports")
def reports_page():
    return render_template("reports.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "vehicle-maintenance-api"})


@app.get("/api/dashboard")
def dashboard():
    with get_connection() as connection:
        vehicles = connection.execute("SELECT COUNT(*) AS total FROM vehicles").fetchone()["total"]
        due_soon = connection.execute("SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status = 'DUE_SOON'").fetchone()["total"]
        overdue = connection.execute("SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status = 'OVERDUE'").fetchone()["total"]
        open_incidents = connection.execute("SELECT COUNT(*) AS total FROM incident_reports WHERE status != 'RESOLVED'").fetchone()["total"]
        active_orders = connection.execute("SELECT COUNT(*) AS total FROM maintenance_orders WHERE status IN ('PENDING', 'IN_PROGRESS')").fetchone()["total"]
    return jsonify({
        "vehicles": vehicles,
        "due_soon": due_soon,
        "overdue": overdue,
        "open_incidents": open_incidents,
        "active_orders": active_orders,
    })


@app.get("/api/maintenance-alerts")
def maintenance_alerts():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT v.id, v.vehicle_code, v.license_plate, v.current_odo,
                   s.schedule_name, s.next_due_odo, s.next_due_date,
                   CASE
                     WHEN (s.next_due_odo IS NOT NULL AND v.current_odo >= s.next_due_odo)
                       OR (s.next_due_date IS NOT NULL AND date(s.next_due_date) < date('now'))
                     THEN 'OVERDUE'
                     WHEN (s.next_due_odo IS NOT NULL AND v.current_odo >= s.next_due_odo - s.warning_before_odo)
                       OR (s.next_due_date IS NOT NULL AND date(s.next_due_date) <= date('now', '+' || s.warning_before_days || ' day'))
                     THEN 'DUE_SOON'
                     ELSE 'AVAILABLE'
                   END AS alert_status
            FROM maintenance_schedules s
            JOIN vehicles v ON v.id = s.vehicle_id
            WHERE s.is_active = 1
            ORDER BY CASE alert_status WHEN 'OVERDUE' THEN 0 WHEN 'DUE_SOON' THEN 1 ELSE 2 END,
                     v.vehicle_code
        """).fetchall()
    return jsonify([dict(row) for row in rows if row["alert_status"] != "AVAILABLE"])


@app.cli.command("init-db")
def initialize_database():
    init_db()
    print("Database initialized successfully.")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
