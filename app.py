from flask import Flask, jsonify, render_template

from database.db import get_connection, init_db

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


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
