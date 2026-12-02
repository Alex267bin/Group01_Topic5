# State Machine Diagram – Phiếu bảo trì

## 1. Mục tiêu

Biểu đồ mô tả vòng đời của một **phiếu bảo trì phương tiện** trong hệ thống quản lý và bảo trì phương tiện.

## 2. Biểu đồ trạng thái

```mermaid
stateDiagram-v2
    direction LR

    [*] --> PENDING: createMaintenanceOrder()
    PENDING --> IN_PROGRESS: approveAndStart() [materialsAvailable] / deductStock()
    PENDING --> CANCELLED: cancelOrder()
    IN_PROGRESS --> COMPLETED: completeOrder() / recordCompletion()
    IN_PROGRESS --> CANCELLED: cancelOrder() / restoreIssuedStock()

    COMPLETED --> [*]
    CANCELLED --> [*]
```

## 3. Mô tả trạng thái

| Trạng thái | Ý nghĩa |
|---|---|
| PENDING | Phiếu đã được tạo và đang chờ duyệt; vật tư chưa bị trừ kho |
| IN_PROGRESS | Phiếu đã được duyệt; vật tư cần dùng đã được kiểm tra và xuất kho |
| COMPLETED | Công việc bảo trì đã hoàn tất; ghi nhận chi phí và cập nhật lịch bảo trì kế tiếp |
| CANCELLED | Phiếu bị hủy; nếu đã xuất vật tư thì phải hoàn kho |

## 4. Sự kiện và điều kiện chuyển trạng thái

| Sự kiện | Trạng thái đích | Điều kiện / hành động |
|---|---|---|
| createMaintenanceOrder() | PENDING | Phương tiện hợp lệ, có ít nhất một hạng mục |
| approveAndStart() | IN_PROGRESS | Kiểm tra đủ tồn kho cho toàn bộ vật tư trước khi trừ kho |
| cancelOrder() | CANCELLED | Chỉ cho phép khi phiếu đang PENDING hoặc IN_PROGRESS |
| completeOrder() | COMPLETED | Chỉ cho phép khi phiếu đang IN_PROGRESS; ghi nhận thời điểm hoàn tất |

## 5. Quy tắc nghiệp vụ

- Phiếu mới được tạo ở trạng thái PENDING.
- Chỉ phiếu PENDING mới được duyệt để chuyển sang IN_PROGRESS.
- Việc kiểm tra và trừ kho phải nằm trong cùng một giao dịch cơ sở dữ liệu.
- Phiếu IN_PROGRESS bị hủy phải hoàn lại lượng vật tư đã xuất.
- Phiếu COMPLETED và CANCELLED là trạng thái kết thúc, không được chuyển tiếp.
- API phiếu hiện ghi nhận thời điểm hoàn tất và trạng thái; cập nhật lịch bảo trì kế tiếp theo ODO/chu kỳ cần tích hợp với module lịch bảo trì trước khi xem là chức năng đã hoàn thành.
