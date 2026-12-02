from flask import Flask, jsonify, render_template

from database.db import get_connection, init_db
from routes.incidents import incidents_bp
from routes.spare_parts import spare_parts_bp

app = Flask(__name__)
app.register_blueprint(incidents_bp)
app.register_blueprint(spare_parts_bp)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/incidents")
def incidents_page():
    return render_template("incidents.html")


@app.get("/spare-parts")
def spare_parts_page():
    return render_template("spare_parts.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "vehicle-maintenance-api"})


@app.get("/api/dashboard")
def dashboard():
    with get_connection() as connection:
        vehicles = connection.execute(
            "SELECT COUNT(*) AS total FROM vehicles"
        ).fetchone()["total"]
        due_soon = connection.execute(
            "SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status = 'DUE_SOON'"
        ).fetchone()["total"]
        overdue = connection.execute(
            "SELECT COUNT(*) AS total FROM vehicles WHERE maintenance_status = 'OVERDUE'"
        ).fetchone()["total"]
        open_incidents = connection.execute(
            "SELECT COUNT(*) AS total FROM incident_reports WHERE status != 'RESOLVED'"
        ).fetchone()["total"]
        active_orders = connection.execute(
            "SELECT COUNT(*) AS total FROM maintenance_orders "
            "WHERE status IN ('PENDING', 'IN_PROGRESS')"
        ).fetchone()["total"]

    return jsonify({
        "vehicles": vehicles,
        "due_soon": due_soon,
        "overdue": overdue,
        "open_incidents": open_incidents,
        "active_orders": active_orders,
    })


@app.cli.command("init-db")
def initialize_database():
    init_db()
    print("Database initialized successfully.")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
