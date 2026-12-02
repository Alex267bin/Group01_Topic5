import unittest

from app import app
from database.db import get_connection, init_db


class MaintenanceOrderApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        self.client = app.test_client()
        with get_connection() as db:
            db.execute("DELETE FROM maintenance_items")
            db.execute("DELETE FROM maintenance_orders")
            db.execute("DELETE FROM incident_reports")
            db.execute("DELETE FROM spare_parts")
            db.execute("DELETE FROM maintenance_schedules")
            db.execute("DELETE FROM odo_history")
            db.execute("DELETE FROM vehicles")
            db.execute("INSERT INTO vehicles (vehicle_code, license_plate, vehicle_type, current_odo) VALUES ('TEST-01', 'TEST-01', 'CAR', 1000)")
            db.execute("INSERT INTO spare_parts (part_code, part_name, unit, unit_price, quantity_in_stock, min_quantity) VALUES ('TEST-P1', 'Test filter', 'piece', 100, 5, 1)")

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
        with get_connection() as db:
            stock = db.execute("SELECT quantity_in_stock FROM spare_parts WHERE part_code='TEST-P1'").fetchone()[0]
        self.assertEqual(stock, 3)
        completed = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "COMPLETED"})
        self.assertEqual(completed.status_code, 200)

    def test_cancel_in_progress_restores_stock(self):
        order = self.create_order().get_json()
        self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "IN_PROGRESS"})
        cancelled = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "CANCELLED"})
        self.assertEqual(cancelled.status_code, 200)
        with get_connection() as db:
            stock = db.execute("SELECT quantity_in_stock FROM spare_parts WHERE part_code='TEST-P1'").fetchone()[0]
        self.assertEqual(stock, 5)

    def test_rejects_insufficient_stock(self):
        order = self.create_order(quantity=8).get_json()
        response = self.client.patch("/api/maintenance-orders/" + str(order["id"]) + "/status", json={"status": "IN_PROGRESS"})
        self.assertEqual(response.status_code, 409)


if __name__ == "__main__":
    unittest.main()