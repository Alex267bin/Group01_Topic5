# Phần 2 – Mô hình nghiệp vụ sự cố và vật tư phụ tùng

> Phạm vi tài liệu này là module Báo cáo sự cố và Danh mục vật tư/phụ tùng (Issue #7). Tên thực thể và trạng thái được đối chiếu với `database/schema.sql` trên nhánh triển khai. Tài liệu Use Case/Activity/Sequence gốc của Chương 2 chưa có trong repository hiện tại, vì vậy đây là bản mô hình hóa theo phạm vi Issue #7 và schema hiện có, chưa thể xác nhận trùng khớp tuyệt đối với tài liệu gốc của nhóm.

## 1. Tác nhân và phạm vi

- **Người dùng quản lý/nhân viên vận hành:** ghi nhận sự cố, theo dõi trạng thái và lập phiếu bảo trì.
- **Nhân viên quản lý vật tư:** tra cứu, thêm, cập nhật và ngừng sử dụng vật tư.
- **Hệ thống:** kiểm tra dữ liệu, kiểm soát chuyển trạng thái và lưu quan hệ giữa sự cố với phiếu bảo trì.

## 2. Use Case

```mermaid
flowchart LR
    U[Nhân viên vận hành]
    M[Quản lý vật tư]
    subgraph SYS[Hệ thống quản lý bảo trì phương tiện]
      UC1((Lập báo cáo sự cố))
      UC2((Xem danh sách sự cố))
      UC3((Cập nhật trạng thái sự cố))
      UC4((Tạo phiếu bảo trì từ sự cố))
      UC5((Tra cứu vật tư))
      UC6((Thêm vật tư))
      UC7((Cập nhật thông tin và đơn giá))
      UC8((Ngừng sử dụng vật tư))
    end
    U --> UC1
    U --> UC2
    U --> UC3
    U --> UC4
    M --> UC5
    M --> UC6
    M --> UC7
    M --> UC8
```

## 3. Activity – Quy trình xử lý sự cố

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Chọn phương tiện]
    B --> C[Nhập tiêu đề, mô tả, mức độ]
    C --> D{Dữ liệu hợp lệ?}
    D -- Không --> E[Thông báo lỗi và nhập lại]
    E --> C
    D -- Có --> F[Lưu báo cáo với trạng thái OPEN]
    F --> G[Tiếp nhận và chuyển PROCESSING]
    G --> H{Cần sửa chữa?}
    H -- Có --> I[Tạo phiếu bảo trì liên kết sự cố]
    H -- Không --> J[Tiếp tục xử lý sự cố]
    I --> J
    J --> K[Chuyển trạng thái RESOLVED]
    K --> L([Kết thúc])
```

## 4. Sequence – Tạo báo cáo sự cố

```mermaid
sequenceDiagram
    actor NV as Nhân viên
    participant UI as Giao diện
    participant API as Flask API
    participant DB as SQLite
    NV->>UI: Nhập thông tin sự cố
    UI->>API: POST /api/incidents
    API->>DB: Kiểm tra vehicle_id
    DB-->>API: Kết quả kiểm tra
    alt Phương tiện tồn tại và dữ liệu hợp lệ
      API->>DB: INSERT incident_reports (OPEN)
      DB-->>API: incident_id
      API-->>UI: 201 Created
      UI-->>NV: Hiển thị báo cáo mới
    else Dữ liệu không hợp lệ
      API-->>UI: 400/404 + thông báo
      UI-->>NV: Hiển thị lỗi
    end
```

## 5. Sequence – Liên kết phiếu bảo trì

```mermaid
sequenceDiagram
    actor NV as Nhân viên
    participant UI as Giao diện
    participant API as Flask API
    participant DB as SQLite
    NV->>UI: Chọn tạo phiếu bảo trì
    UI->>API: POST /api/incidents/{id}/maintenance-order
    API->>DB: Đọc incident và kiểm tra trạng thái
    API->>DB: Kiểm tra phiếu đã liên kết
    alt Sự cố hợp lệ và chưa có phiếu
      API->>DB: INSERT maintenance_orders (incident_id, vehicle_id)
      DB-->>API: order_id
      API-->>UI: 201 + order_code
    else Không hợp lệ hoặc đã liên kết
      API-->>UI: 404/409 + thông báo
    end
```

## 6. Quy tắc dữ liệu và trạng thái

- Báo cáo sự cố dùng bảng `incident_reports`, liên kết phương tiện qua `vehicle_id`.
- Mức độ: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- Trạng thái sự cố chỉ đi theo chiều: `OPEN → PROCESSING → RESOLVED`; không cho phép bỏ qua hoặc quay ngược trạng thái.
- Khi cần sửa chữa, tạo bản ghi `maintenance_orders` và lưu `incident_id` để liên kết. Ứng dụng kiểm tra sự cố tồn tại, chưa hoàn tất và chưa có phiếu liên kết trước khi tạo.
- Danh mục vật tư dùng bảng `spare_parts`: `part_code`, `part_name`, `unit`, `unit_price`, `quantity_in_stock`, `min_quantity`, `is_active`.
- Đơn giá và số lượng không âm; mã vật tư là duy nhất. Xóa trên giao diện là ngừng sử dụng (`is_active = 0`) để giữ lịch sử tham chiếu.
