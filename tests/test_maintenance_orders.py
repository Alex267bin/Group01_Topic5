import tempfile
import unittest
from pathlib import Path

from app import app
from database import db


class MaintenanceOrderApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_database_path = db.DATABASE_PATH
        db.DATABASE_PATH = Path(cls.temp_dir.name) / "maintenance-test.db"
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
            connection.execute("INSERT INTO vehicles (vehicle_code, license_plate, vehicle_type, current_odo) VALUES ('TEST-01', 'TEST-01', 'CAR', 1000)")
            connection.execute("INSERT INTO spare_parts (part_code, part_name, unit, unit_price, quantity_in_stock, min_quantity) VALUES ('TEST-P1', 'Test filter', 'piece', 100, 5, 1)")

    def create_order(self, quantity=2):
        options = self.client.get("/api/maintenance-orders/options").get_json()
        return self.client.post("/api/maintenance-orders", json={
            "vehicle_id": options["vehicles"][0]["id"],
            "title": "Periodic service",
            "items": [{"item_name": "Replace filter", "part_id": options["spare_parts"][0]["id"], "quantity": quantity, "labor_cost": 50}]
        })

    def test_create_order_calculates_cost_and_pending_status(self):
        response = self.create_order()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["status"], "PENDING")
        self.assertEqual(response.get_json()["total_cost"], 250)

    def test_approve_deducts_stock_and_complete(self):
        order = self.create_order().get_json()
        response = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "IN_PROGRESS"})
        self.assertEqual(response.status_code, 200)
        with db.get_connection() as connection:
            stock = connection.execute("SELECT quantity_in_stock FROM spare_parts WHERE part_code='TEST-P1'").fetchone()[0]
        self.assertEqual(stock, 3)
        completed = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "COMPLETED"})
        self.assertEqual(completed.status_code, 200)

    def test_cancel_in_progress_restores_stock(self):
        order = self.create_order().get_json()
        self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "IN_PROGRESS"})
        cancelled = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "CANCELLED"})
        self.assertEqual(cancelled.status_code, 200)
        with db.get_connection() as connection:
            stock = connection.execute("SELECT quantity_in_stock FROM spare_parts WHERE part_code='TEST-P1'").fetchone()[0]
        self.assertEqual(stock, 5)

    def test_rejects_insufficient_stock(self):
        order = self.create_order(quantity=8).get_json()
        response = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "IN_PROGRESS"})
        self.assertEqual(response.status_code, 409)

    def test_rejects_empty_items(self):
        response = self.client.post("/api/maintenance-orders", json={
            "vehicle_id": 1, "title": "Empty order", "items": []
        })
        self.assertEqual(response.status_code, 400)

    def test_rejects_fractional_material_quantity(self):
        options = self.client.get("/api/maintenance-orders/options").get_json()
        response = self.client.post("/api/maintenance-orders", json={
            "vehicle_id": options["vehicles"][0]["id"],
            "title": "Invalid quantity",
            "items": [{"item_name": "Filter", "part_id": options["spare_parts"][0]["id"],
                       "quantity": 1.5, "labor_cost": 50}]
        })
        self.assertEqual(response.status_code, 400)

    def test_rejects_non_finite_labor_cost(self):
        options = self.client.get("/api/maintenance-orders/options").get_json()
        response = self.client.post("/api/maintenance-orders", json={
            "vehicle_id": options["vehicles"][0]["id"],
            "title": "Invalid cost",
            "items": [{"item_name": "Inspection", "quantity": 0, "labor_cost": "NaN"}]
        })
        self.assertEqual(response.status_code, 400)

    def test_maintenance_order_page_and_alert_api_are_registered(self):
        self.assertEqual(self.client.get("/maintenance-orders").status_code, 200)
        self.assertEqual(self.client.get("/api/maintenance-alerts").status_code, 200)


if __name__ == "__main__":
    unittest.main()