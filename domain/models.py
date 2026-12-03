"""Domain models matching the SQLite schema.

These dataclasses are lightweight domain objects, not an ORM. SQL and
transaction handling remain in the Flask route/database layer.
"""
from dataclasses import asdict, dataclass, fields
from typing import Any


class RowModel:
    @classmethod
    def from_row(cls, row):
        values = dict(row)
        allowed = {field.name for field in fields(cls)}
        return cls(**{key: value for key, value in values.items() if key in allowed})

    def to_dict(self):
        return asdict(self)


@dataclass
class Vehicle(RowModel):
    id: int | None = None
    vehicle_code: str | None = None
    license_plate: str | None = None
    vehicle_type: str | None = None
    brand: str | None = None
    model: str | None = None
    manufacture_year: int | None = None
    current_odo: int = 0
    vehicle_status: str = "AVAILABLE"
    maintenance_status: str = "AVAILABLE"
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    def update_odometer(self, new_odo: int):
        if isinstance(new_odo, bool) or not isinstance(new_odo, int):
            raise ValueError("ODO phải là số nguyên.")
        if new_odo <= self.current_odo:
            raise ValueError("ODO mới phải lớn hơn ODO hiện tại.")
        self.current_odo = new_odo


@dataclass
class Incident(RowModel):
    id: int | None = None
    incident_code: str | None = None
    vehicle_id: int | None = None
    title: str | None = None
    description: str | None = None
    severity: str = "MEDIUM"
    status: str = "OPEN"
    reported_by: int | None = None
    reported_at: str | None = None
    resolved_at: str | None = None

    TRANSITIONS = {
        "OPEN": "PROCESSING",
        "PROCESSING": "RESOLVED",
    }

    def transition_to(self, target: str):
        expected = self.TRANSITIONS.get(self.status)
        if target != expected:
            raise ValueError(f"Không thể chuyển sự cố từ {self.status} sang {target}.")
        self.status = target


@dataclass
class SparePart(RowModel):
    id: int | None = None
    part_code: str | None = None
    part_name: str | None = None
    unit: str = "piece"
    unit_price: float = 0.0
    quantity_in_stock: int = 0
    min_quantity: int = 0
    is_active: int = 1
    created_at: str | None = None
    updated_at: str | None = None

    def adjust_stock(self, delta: int):
        if isinstance(delta, bool) or not isinstance(delta, int):
            raise ValueError("Số lượng thay đổi phải là số nguyên.")
        new_quantity = self.quantity_in_stock + delta
        if new_quantity < 0:
            raise ValueError("Số lượng tồn kho không được âm.")
        self.quantity_in_stock = new_quantity

    def deactivate(self):
        self.is_active = 0


@dataclass
class MaintenanceOrder(RowModel):
    id: int | None = None
    order_code: str | None = None
    vehicle_id: int | None = None
    incident_id: int | None = None
    title: str | None = None
    description: str | None = None
    status: str = "PENDING"
    opened_at: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    total_cost: float = 0.0
    next_due_odo: int | None = None
    next_due_date: str | None = None
    created_by: int | None = None

    TRANSITIONS = {
        "PENDING": {"IN_PROGRESS", "CANCELLED"},
        "IN_PROGRESS": {"COMPLETED", "CANCELLED"},
        "COMPLETED": set(),
        "CANCELLED": set(),
    }

    def transition_to(self, target: str):
        if target not in self.TRANSITIONS.get(self.status, set()):
            raise ValueError(f"Không thể chuyển phiếu từ {self.status} sang {target}.")
        self.status = target


@dataclass
class MaintenanceOrderItem(RowModel):
    id: int | None = None
    order_id: int | None = None
    item_name: str | None = None
    description: str | None = None
    labor_cost: float = 0.0
    part_id: int | None = None
    quantity: int = 0
    unit_price: float = 0.0
    line_total: float = 0.0

    def calculate_line_total(self):
        if self.labor_cost < 0 or self.quantity < 0 or self.unit_price < 0:
            raise ValueError("Chi phí, số lượng và đơn giá không được âm.")
        self.line_total = self.labor_cost + self.quantity * self.unit_price
        return self.line_total
