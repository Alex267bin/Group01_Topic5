-- Du lieu minh hoa gia dinh, khong phai du lieu phuong tien thuc te.
INSERT OR IGNORE INTO vehicles
(vehicle_code, license_plate, vehicle_type, brand, model, manufacture_year, current_odo, vehicle_status, maintenance_status, notes)
VALUES
('VH-001', '51A-123.45', 'Ô tô', 'Toyota', 'Vios', 2022, 24500, 'AVAILABLE', 'DUE_SOON', 'Dữ liệu demo'),
('VH-002', '51B-678.90', 'Xe tải', 'Isuzu', 'QKR', 2021, 58200, 'AVAILABLE', 'OVERDUE', 'Dữ liệu demo'),
('VH-003', '59A-111.22', 'Ô tô', 'Hyundai', 'Accent', 2023, 8100, 'AVAILABLE', 'AVAILABLE', 'Dữ liệu demo');

INSERT OR IGNORE INTO maintenance_schedules
(vehicle_id, schedule_name, interval_odo, interval_days, next_due_odo, next_due_date, warning_before_odo, warning_before_days)
SELECT v.id, 'Bảo dưỡng định kỳ', 5000, 180, 25000, date('now', '+20 day'), 500, 15
FROM vehicles v
WHERE v.vehicle_code = 'VH-001'
  AND NOT EXISTS (SELECT 1 FROM maintenance_schedules s WHERE s.vehicle_id = v.id AND s.schedule_name = 'Bảo dưỡng định kỳ');

INSERT OR IGNORE INTO maintenance_schedules
(vehicle_id, schedule_name, interval_odo, interval_days, next_due_odo, next_due_date, warning_before_odo, warning_before_days)
SELECT v.id, 'Bảo dưỡng định kỳ', 10000, 180, 58000, date('now', '-10 day'), 500, 15
FROM vehicles v
WHERE v.vehicle_code = 'VH-002'
  AND NOT EXISTS (SELECT 1 FROM maintenance_schedules s WHERE s.vehicle_id = v.id AND s.schedule_name = 'Bảo dưỡng định kỳ');

INSERT OR IGNORE INTO spare_parts
(part_code, part_name, unit, unit_price, quantity_in_stock, min_quantity)
VALUES
('PT-001', 'Lọc dầu động cơ', 'cái', 180000, 12, 3),
('PT-002', 'Lọc gió động cơ', 'cái', 220000, 8, 2),
('PT-003', 'Dầu động cơ 4L', 'bình', 450000, 15, 4);

INSERT OR IGNORE INTO incident_reports
(incident_code, vehicle_id, title, description, severity, status)
SELECT 'SC-001', id, 'Động cơ phát tiếng ồn', 'Mô tả sự cố minh họa để kiểm thử quy trình.', 'MEDIUM', 'OPEN'
FROM vehicles WHERE vehicle_code = 'VH-003';
