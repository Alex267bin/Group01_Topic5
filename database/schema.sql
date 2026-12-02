PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'MANAGER', 'TECHNICIAN', 'VIEWER')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_code TEXT NOT NULL UNIQUE,
    license_plate TEXT NOT NULL UNIQUE,
    vehicle_type TEXT NOT NULL,
    brand TEXT,
    model TEXT,
    manufacture_year INTEGER,
    current_odo INTEGER NOT NULL DEFAULT 0 CHECK (current_odo >= 0),
    vehicle_status TEXT NOT NULL DEFAULT 'AVAILABLE'
        CHECK (vehicle_status IN ('AVAILABLE', 'MAINTENANCE', 'INACTIVE')),
    maintenance_status TEXT NOT NULL DEFAULT 'AVAILABLE'
        CHECK (maintenance_status IN ('AVAILABLE', 'DUE_SOON', 'OVERDUE')),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS odo_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER NOT NULL,
    previous_odo INTEGER NOT NULL CHECK (previous_odo >= 0),
    new_odo INTEGER NOT NULL CHECK (new_odo >= previous_odo),
    recorded_by INTEGER,
    note TEXT,
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
    FOREIGN KEY (recorded_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS maintenance_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER NOT NULL,
    schedule_name TEXT NOT NULL,
    interval_odo INTEGER CHECK (interval_odo IS NULL OR interval_odo > 0),
    interval_days INTEGER CHECK (interval_days IS NULL OR interval_days > 0),
    next_due_odo INTEGER CHECK (next_due_odo IS NULL OR next_due_odo >= 0),
    next_due_date TEXT,
    warning_before_odo INTEGER NOT NULL DEFAULT 500 CHECK (warning_before_odo >= 0),
    warning_before_days INTEGER NOT NULL DEFAULT 15 CHECK (warning_before_days >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS maintenance_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_code TEXT NOT NULL UNIQUE,
    vehicle_id INTEGER NOT NULL,
    incident_id INTEGER,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')),
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TEXT,
    completed_at TEXT,
    total_cost REAL NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    next_due_odo INTEGER,
    next_due_date TEXT,
    created_by INTEGER,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
    FOREIGN KEY (incident_id) REFERENCES incident_reports(id) ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS spare_parts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_code TEXT NOT NULL UNIQUE,
    part_name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'piece',
    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0),
    quantity_in_stock INTEGER NOT NULL DEFAULT 0 CHECK (quantity_in_stock >= 0),
    min_quantity INTEGER NOT NULL DEFAULT 0 CHECK (min_quantity >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS maintenance_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    item_name TEXT NOT NULL,
    description TEXT,
    labor_cost REAL NOT NULL DEFAULT 0 CHECK (labor_cost >= 0),
    part_id INTEGER,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0),
    line_total REAL NOT NULL DEFAULT 0 CHECK (line_total >= 0),
    FOREIGN KEY (order_id) REFERENCES maintenance_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (part_id) REFERENCES spare_parts(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS incident_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_code TEXT NOT NULL UNIQUE,
    vehicle_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'MEDIUM'
        CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status TEXT NOT NULL DEFAULT 'OPEN'
        CHECK (status IN ('OPEN', 'PROCESSING', 'RESOLVED')),
    reported_by INTEGER,
    reported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TEXT,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
    FOREIGN KEY (reported_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(vehicle_status, maintenance_status);
CREATE INDEX IF NOT EXISTS idx_odo_history_vehicle ON odo_history(vehicle_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_orders_vehicle ON maintenance_orders(vehicle_id, status);
CREATE INDEX IF NOT EXISTS idx_incidents_vehicle ON incident_reports(vehicle_id, status);

-- Mỗi sự cố chỉ được liên kết tối đa với một phiếu bảo trì.
CREATE UNIQUE INDEX IF NOT EXISTS idx_maintenance_orders_incident_unique
    ON maintenance_orders(incident_id) WHERE incident_id IS NOT NULL;
