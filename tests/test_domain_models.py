import unittest

from domain.models import (
    Incident,
    MaintenanceOrder,
    MaintenanceOrderItem,
    SparePart,
    Vehicle,
)


class DomainModelTests(unittest.TestCase):
    def test_vehicle_odometer_must_increase(self):
        vehicle = Vehicle(current_odo=1000)
        vehicle.update_odometer(1200)
        self.assertEqual(vehicle.current_odo, 1200)
        with self.assertRaises(ValueError):
            vehicle.update_odometer(1100)

    def test_incident_status_transition_is_sequential(self):
        incident = Incident(status="OPEN")
        incident.transition_to("PROCESSING")
        incident.transition_to("RESOLVED")
        self.assertEqual(incident.status, "RESOLVED")
        with self.assertRaises(ValueError):
            Incident(status="OPEN").transition_to("RESOLVED")

    def test_spare_part_stock_cannot_be_negative(self):
        part = SparePart(quantity_in_stock=5)
        part.adjust_stock(-2)
        self.assertEqual(part.quantity_in_stock, 3)
        with self.assertRaises(ValueError):
            part.adjust_stock(-4)

    def test_maintenance_order_status_transition(self):
        order = MaintenanceOrder(status="PENDING")
        order.transition_to("IN_PROGRESS")
        order.transition_to("COMPLETED")
        self.assertEqual(order.status, "COMPLETED")
        with self.assertRaises(ValueError):
            order.transition_to("CANCELLED")

    def test_maintenance_item_calculates_labor_and_parts(self):
        item = MaintenanceOrderItem(labor_cost=50000, quantity=2, unit_price=125000)
        self.assertEqual(item.calculate_line_total(), 300000)


if __name__ == "__main__":
    unittest.main()
