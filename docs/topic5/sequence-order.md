# Sequence Diagram – Quy trình phiếu bảo trì

## 1. Mục tiêu

Biểu đồ mô tả các tương tác giữa người dùng, giao diện, Flask API và SQLite trong quy trình tạo, duyệt, thực hiện, hoàn thành hoặc hủy phiếu bảo trì.

## 2. Thành phần tham gia

| Thành phần | Trách nhiệm |
|---|---|
| Điều phối viên | Tạo, duyệt và theo dõi phiếu bảo trì |
| MaintenanceOrderUI | Gửi yêu cầu và hiển thị kết quả |
| MaintenanceOrderAPI | Kiểm tra dữ liệu, điều phối nghiệp vụ phiếu |
| InventoryService | Kiểm tra tồn kho, xuất kho và hoàn kho |
| MaintenanceScheduleService | Xác định lịch bảo trì tiếp theo |
| SQLite | Lưu phiếu, hạng mục, vật tư và lịch bảo trì |

## 3. Luồng tạo và duyệt phiếu

```mermaid
sequenceDiagram
    autonumber
    actor Coordinator as Điều phối viên
    participant UI as MaintenanceOrderUI
    participant API as Flask API
    participant DB as SQLite
    participant INV as InventoryService

    Coordinator->>UI: Nhập phương tiện, nội dung, hạng mục
    UI->>API: POST /api/maintenance-orders
    API->>DB: Kiểm tra phương tiện và vật tư
    DB-->>API: Dữ liệu hợp lệ
    API->>DB: Tạo phiếu PENDING và lưu hạng mục
    DB-->>API: order_id, order_code
    API-->>UI: 201 Created
    UI-->>Coordinator: Hiển thị phiếu chờ duyệt

    Coordinator->>UI: Duyệt / bắt đầu
    UI->>API: PATCH /api/maintenance-orders/{id}/status
    API->>DB: BEGIN IMMEDIATE
    API->>INV: Kiểm tra tồn kho tất cả vật tư
    INV->>DB: Đọc số lượng tồn
    DB-->>INV: Số lượng hiện có
    alt Tồn kho đủ
        INV->>DB: Trừ số lượng vật tư
        API->>DB: Cập nhật trạng thái IN_PROGRESS
        API->>DB: COMMIT
        API-->>UI: 200 OK – IN_PROGRESS
        UI-->>Coordinator: Hiển thị đang thực hiện
    else Thiếu vật tư
        API->>DB: ROLLBACK
        API-->>UI: 409 Conflict
        UI-->>Coordinator: Thông báo không đủ tồn kho
    end
```

## 4. Luồng hoàn thành hoặc hủy phiếu

```mermaid
sequenceDiagram
    autonumber
    actor Coordinator as Điều phối viên
    participant UI as MaintenanceOrderUI
    participant API as Flask API
    participant DB as SQLite
    participant INV as InventoryService
    participant SCH as MaintenanceScheduleService

    alt Hoàn thành
        Coordinator->>UI: Xác nhận hoàn thành
        UI->>API: PATCH status=COMPLETED
        API->>DB: Kiểm tra phiếu đang IN_PROGRESS
        API->>DB: Ghi nhận completed_at và COMPLETED
        API->>SCH: Yêu cầu cập nhật lịch bảo trì kế tiếp
        SCH->>DB: Cập nhật next_due_odo / next_due_date
        API-->>UI: Trả kết quả hoàn tất
    else Hủy phiếu đang thực hiện
        Coordinator->>UI: Hủy phiếu
        UI->>API: PATCH status=CANCELLED
        API->>DB: Kiểm tra phiếu đang IN_PROGRESS
        API->>INV: Hoàn trả vật tư đã xuất
        INV->>DB: Cộng lại số lượng tồn
        API->>DB: Cập nhật trạng thái CANCELLED
        API-->>UI: Trả kết quả hủy
    end
```

## 5. Luồng ngoại lệ

- Phương tiện không tồn tại: API trả về 404 Not Found.
- Dữ liệu phiếu không hợp lệ: API trả về 400 Bad Request.
- Vật tư không tồn tại hoặc đã ngừng sử dụng: API từ chối tạo phiếu.
- Không đủ tồn kho khi duyệt: API trả về 409 Conflict, không trừ một phần vật tư.
- Chuyển trạng thái không đúng thứ tự: API từ chối và giữ nguyên trạng thái hiện tại.

## 6. Lưu ý về phạm vi triển khai

Các API phiếu bảo trì hiện thực hóa việc tạo phiếu, kiểm tra/xuất/hoàn vật tư và chuyển trạng thái. Việc tự động cập nhật next_due_odo / next_due_date khi hoàn thành cần được tích hợp với module lịch bảo trì và ODO của hệ thống trước khi nghiệm thu end-to-end.
