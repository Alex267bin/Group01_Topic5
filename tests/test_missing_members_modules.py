import tempfile
import unittest
from pathlib import Path

from app import app
from database import db


class MissingMembersModulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_database_path = db.DATABASE_PATH
        db.DATABASE_PATH = Path(cls.temp_dir.name) / "modules-test.db"
        db.init_db()
        app.config.update(TESTING=True)

    @classmethod
    def tearDownClass(cls):
        db.DATABASE_PATH = cls.original_database_path
        cls.temp_dir.cleanup()

    def setUp(self):
        self.client = app.test_client()
        with db.get_connection() as connection:
            connection.execute("DELETE FROM maintenance_items")
            connection.execute("DELETE FROM maintenance_orders")
            connection.execute("DELETE FROM incident_reports")
            connection.execute("DELETE FROM spare_parts")
            connection.execute("DELETE FROM maintenance_schedules")
            connection.execute("DELETE FROM odo_history")
            connection.execute("DELETE FROM vehicles")

    def create_vehicle(self):
        response = self.client.post("/api/vehicles", json={
            "vehicle_code": "VH-T01", "license_plate": "TEST-01",
            "vehicle_type": "Car", "current_odo": 1000
        })
        self.assertEqual(response.status_code, 201)
        return response.get_json()["id"]

    def test_vehicle_crud_and_odo_monotonic(self):
        vehicle_id = self.create_vehicle()
        detail = self.client.get(f"/api/vehicles/{vehicle_id}")
        self.assertEqual(detail.status_code, 200)
        lower = self.client.post(f"/api/vehicles/{vehicle_id}/odo", json={"new_odo": 900})
        self.assertEqual(lower.status_code, 400)
        higher = self.client.post(f"/api/vehicles/{vehicle_id}/odo", json={"new_odo": 1200})
        self.assertEqual(higher.status_code, 200)
        history = self.client.get(f"/api/vehicles/{vehicle_id}/odo-history")
        self.assertEqual(len(history.get_json()), 2)

    def test_maintenance_due_soon_and_overdue_from_odo(self):
        vehicle_id = self.create_vehicle()
        schedule = self.client.post(f"/api/vehicles/{vehicle_id}/schedules", json={
            "schedule_name": "Periodic", "interval_odo": 5000,
            "next_due_odo": 1500, "warning_before_odo": 500
        })
        self.assertEqual(schedule.status_code, 201)
        due_soon = self.client.get(f"/api/vehicles/{vehicle_id}").get_json()
        self.assertEqual(due_soon["maintenance_status"], "DUE_SOON")
        self.client.post(f"/api/vehicles/{vehicle_id}/odo", json={"new_odo": 1500})
        overdue = self.client.get(f"/api/vehicles/{vehicle_id}").get_json()
        self.assertEqual(overdue["maintenance_status"], "OVERDUE")

    def test_complete_order_advances_schedule(self):
        vehicle_id = self.create_vehicle()
        self.client.post(f"/api/vehicles/{vehicle_id}/schedules", json={
            "schedule_name": "Periodic", "interval_odo": 5000,
            "interval_days": 180, "next_due_odo": 1000
        })
        with db.get_connection() as connection:
            connection.execute("""
                INSERT INTO maintenance_orders (order_code, vehicle_id, title, status, total_cost)
                VALUES ('WO-TEST', ?, 'Service', 'IN_PROGRESS', 300)
            """, (vehicle_id,))
            order_id = connection.execute("SELECT id FROM maintenance_orders WHERE order_code='WO-TEST'").fetchone()["id"]
        response = self.client.patch(f"/api/maintenance-orders/{order_id}/status", json={"status": "COMPLETED"})
        self.assertEqual(response.status_code, 200)
        detail = self.client.get(f"/api/vehicles/{vehicle_id}").get_json()
        self.assertEqual(detail["maintenance_schedules"][0]["next_due_odo"], 6000)
        self.assertEqual(detail["vehicle_status"], "AVAILABLE")

    def test_reports_endpoints(self):
        vehicle_id = self.create_vehicle()
        self.assertEqual(self.client.get("/api/reports/summary").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/by-vehicle").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/by-period?period=month").status_code, 200)
        self.assertEqual(self.client.get(f"/api/reports/vehicle-history/{vehicle_id}").status_code, 200)

    def test_rejects_invalid_odo_and_vehicle(self):
        response = self.client.post("/api/vehicles", json={
            "vehicle_code": "VH-T02", "license_plate": "TEST-02",
            "vehicle_type": "Car", "current_odo": -1
        })
        self.assertEqual(response.status_code, 400)
        vehicle_id = self.create_vehicle()
        fractional = self.client.post(f"/api/vehicles/{vehicle_id}/odo", json={"new_odo": 1200.5})
        self.assertEqual(fractional.status_code, 400)
        self.assertEqual(self.client.get("/api/vehicles/999").status_code, 404)

    def test_report_splits_labor_and_material_costs(self):
        vehicle_id = self.create_vehicle()
        with db.get_connection() as connection:
            connection.execute("""
                INSERT INTO maintenance_orders
                (order_code, vehicle_id, title, status, total_cost, completed_at)
                VALUES ('WO-REPORT', ?, 'Report service', 'COMPLETED', 250, '2026-01-15T10:00:00')
            """, (vehicle_id,))
            order_id = connection.execute(
                "SELECT id FROM maintenance_orders WHERE order_code='WO-REPORT'"
            ).fetchone()["id"]
            connection.execute("""
                INSERT INTO maintenance_items
                (order_id, item_name, labor_cost, quantity, unit_price, line_total)
                VALUES (?, 'Oil service', 50, 2, 100, 250)
            """, (order_id,))
        summary = self.client.get("/api/reports/summary?year=2026").get_json()
        self.assertEqual(summary["completed_orders"], 1)
        self.assertEqual(summary["total_cost"], 250)
        by_vehicle = self.client.get("/api/reports/by-vehicle?year=2026").get_json()
        self.assertEqual(by_vehicle[0]["labor_cost"], 50)
        self.assertEqual(by_vehicle[0]["material_cost"], 200)
        by_period = self.client.get("/api/reports/by-period?period=month&year=2026").get_json()
        self.assertEqual(by_period[0]["period"], "2026-01")
        self.assertEqual(by_period[0]["total_cost"], 250)


if __name__ == "__main__":
    unittest.main()
