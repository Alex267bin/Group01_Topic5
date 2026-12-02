import tempfile
import unittest
from pathlib import Path

from database import db
from app import app


class Issue7ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.original_database_path = db.DATABASE_PATH
        db.DATABASE_PATH = Path(cls.temp_dir.name) / "test.db"
        db.init_db()
        with db.get_connection() as connection:
            connection.execute(
                """INSERT INTO vehicles
                   (vehicle_code, license_plate, vehicle_type, current_odo)
                   VALUES ('VH-TEST', 'TEST-001', 'CAR', 1000)"""
            )
        app.config.update(TESTING=True)
        cls.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        db.DATABASE_PATH = cls.original_database_path
        cls.temp_dir.cleanup()

    def test_incident_status_must_follow_order(self):
        created = self.client.post("/api/incidents", json={
            "vehicle_id": 1, "title": "Kiểm tra phanh",
            "description": "Phanh có tiếng kêu", "severity": "HIGH"
        })
        self.assertEqual(created.status_code, 201)
        incident_id = created.get_json()["id"]

        invalid = self.client.patch(
            f"/api/incidents/{incident_id}/status", json={"status": "RESOLVED"}
        )
        self.assertEqual(invalid.status_code, 400)

        processing = self.client.patch(
            f"/api/incidents/{incident_id}/status", json={"status": "PROCESSING"}
        )
        self.assertEqual(processing.status_code, 200)
        resolved = self.client.patch(
            f"/api/incidents/{incident_id}/status", json={"status": "RESOLVED"}
        )
        self.assertEqual(resolved.status_code, 200)

    def test_incident_can_create_linked_maintenance_order_once(self):
        created = self.client.post("/api/incidents", json={
            "vehicle_id": 1, "title": "Đèn cảnh báo",
            "description": "Đèn cảnh báo bật", "severity": "MEDIUM"
        })
        incident_id = created.get_json()["id"]
        first = self.client.post(
            f"/api/incidents/{incident_id}/maintenance-order",
            json={"title": "Kiểm tra hệ thống"}
        )
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            f"/api/incidents/{incident_id}/maintenance-order",
            json={"title": "Tạo trùng"}
        )
        self.assertEqual(second.status_code, 409)

    def test_spare_part_create_and_soft_delete(self):
        created = self.client.post("/api/spare-parts", json={
            "part_code": "PT-TEST", "part_name": "Lọc gió",
            "unit": "cái", "unit_price": 125000,
            "quantity_in_stock": 4, "min_quantity": 2
        })
        self.assertEqual(created.status_code, 201)
        part_id = created.get_json()["id"]
        deleted = self.client.delete(f"/api/spare-parts/{part_id}")
        self.assertEqual(deleted.status_code, 200)
        listed = self.client.get("/api/spare-parts")
        self.assertEqual(listed.get_json(), [])


if __name__ == "__main__":
    unittest.main()
