# Issue #8 – Cơ sở dữ liệu và nghiệp vụ bảo trì cốt lõi

## 1. Mô hình dữ liệu

```mermaid
erDiagram
    VEHICLE ||--o{ ODO_HISTORY : records
    VEHICLE ||--o{ MAINTENANCE_SCHEDULE : has
    VEHICLE ||--o{ MAINTENANCE_ORDER : receives
    INCIDENT_REPORT o|--o| MAINTENANCE_ORDER : creates
    MAINTENANCE_ORDER ||--|{ MAINTENANCE_ITEM : contains
    SPARE_PART o|--o{ MAINTENANCE_ITEM : used_in

    VEHICLE {
        int id PK
        string vehicle_code UK
        string license_plate UK
        int current_odo
        string vehicle_status
        string maintenance_status
    }
    ODO_HISTORY {
        int id PK
        int vehicle_id FK
        int previous_odo
        int new_odo
        datetime recorded_at
    }
    MAINTENANCE_SCHEDULE {
        int id PK
        int vehicle_id FK
        int interval_odo
        int interval_days
        int next_due_odo
        date next_due_date
    }
    MAINTENANCE_ORDER {
        int id PK
        int vehicle_id FK
        int incident_id FK
        string status
        decimal total_cost
        datetime completed_at
    }
    MAINTENANCE_ITEM {
        int id PK
        int order_id FK
        int part_id FK
        int quantity
        decimal labor_cost
        decimal unit_price
        decimal line_total
    }
    SPARE_PART {
        int id PK
        string part_code UK
        int quantity_in_stock
        decimal unit_price
    }
    INCIDENT_REPORT {
        int id PK
        int vehicle_id FK
        string status
    }
```

## 2. Kiến trúc xử lý

```mermaid
flowchart TD
    A[HTML / JavaScript] --> B[Flask Routes]
    B --> C[Maintenance Service]
    B --> D[SQLite Database]
    C --> D
    D --> E[Vehicle / ODO History]
    D --> F[Maintenance Schedule]
    D --> G[Maintenance Order / Items]
    D --> H[Spare Parts / Incident]
```

## 3. Tính trạng thái hạn bảo trì
Mỗi lịch đang hoạt động được đánh giá theo ODO và ngày đến hạn:
- OVERDUE: ODO hiện tại đạt/vượt ODO đến hạn hoặc ngày đến hạn đã qua.
- DUE_SOON: chưa quá hạn nhưng ODO nằm trong ngưỡng cảnh báo hoặc ngày đến hạn nằm trong số ngày cảnh báo.
- AVAILABLE: không thỏa hai điều kiện trên.

Trạng thái tổng hợp của phương tiện ưu tiên theo thứ tự: OVERDUE → DUE_SOON → AVAILABLE.

## 4. Hoàn tất phiếu bảo trì
Khi chuyển phiếu từ IN_PROGRESS sang COMPLETED trong một giao dịch:
1. Tính lại tổng chi phí từ các hạng mục đã lưu.
2. Ghi thời điểm hoàn tất.
3. Với mỗi lịch bảo trì đang hoạt động:
   - next_due_odo = current_odo + interval_odo nếu có chu kỳ ODO.
   - next_due_date = completed_date + interval_days nếu có chu kỳ ngày.
4. Tính lại trạng thái hạn bảo trì.
5. Đưa trạng thái vận hành của phương tiện về AVAILABLE.

Nếu lịch không khai báo một loại chu kỳ thì giá trị đến hạn tương ứng được giữ nguyên.

## 5. Trạng thái phiếu

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> IN_PROGRESS
    PENDING --> CANCELLED
    IN_PROGRESS --> COMPLETED
    IN_PROGRESS --> CANCELLED
    COMPLETED --> [*]
    CANCELLED --> [*]
```

## 6. Ánh xạ mã nguồn
- database/schema.sql: cấu trúc bảng và ràng buộc.
- database/seed.sql: dữ liệu minh họa.
- services/maintenance.py: tính hạn và cập nhật lịch sau bảo trì.
- routes/vehicles.py: CRUD phương tiện, ODO, lịch bảo trì.
- routes/maintenance_orders.py: hoàn tất phiếu và đồng bộ lịch.
