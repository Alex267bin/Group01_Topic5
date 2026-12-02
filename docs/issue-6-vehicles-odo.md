# Issue #6 – Quản lý phương tiện và cập nhật ODO

## Phạm vi triển khai
Module sử dụng Python Flask, SQLite, HTML, CSS và JavaScript, kế thừa cấu trúc dữ liệu chung của hệ thống.

### Chức năng

| Chức năng | API | Quy tắc |
|---|---|---|
| Danh sách phương tiện | GET /api/vehicles | Hỗ trợ lọc theo trạng thái hoạt động và trạng thái hạn bảo trì |
| Thêm phương tiện | POST /api/vehicles | Mã phương tiện và biển số là duy nhất; ODO là số nguyên không âm |
| Xem chi tiết | GET /api/vehicles/{id} | Trả về thông tin xe và các lịch bảo trì |
| Chỉnh sửa | PUT /api/vehicles/{id} | Không thay đổi ODO qua form chỉnh sửa để tránh bỏ qua lịch sử |
| Cập nhật ODO | POST /api/vehicles/{id}/odo | ODO mới phải lớn hơn ODO hiện tại; lưu bản ghi lịch sử |
| Lịch sử ODO | GET /api/vehicles/{id}/odo-history | Sắp xếp lần cập nhật mới nhất trước |
| Quản lý lịch | GET/POST /api/vehicles/{id}/schedules | Khai báo chu kỳ theo ODO hoặc ngày |

## Quy tắc cập nhật ODO
1. Nhận new_odo và ghi chú từ giao diện.
2. Mở giao dịch SQLite BEGIN IMMEDIATE.
3. Kiểm tra phương tiện có tồn tại.
4. So sánh ODO mới với ODO hiện tại; từ chối nếu nhỏ hơn hoặc bằng.
5. Cập nhật vehicles.current_odo.
6. Thêm bản ghi odo_history gồm ODO cũ, ODO mới, ghi chú và thời điểm.
7. Tính lại maintenance_status theo các lịch bảo trì đang hoạt động.

## Giao diện
Trang /vehicles cung cấp:
- Bảng danh sách và lọc trạng thái.
- Form thêm/chỉnh sửa phương tiện.
- Form cập nhật ODO.
- Các liên kết điều hướng sang phiếu bảo trì, sự cố, vật tư và báo cáo.

## Ánh xạ yêu cầu
| Yêu cầu trong Issue #6 | Thành phần mã nguồn |
|---|---|
| Thêm/sửa/xem/lọc phương tiện | routes/vehicles.py |
| Lưu lịch sử ODO | odo_history, API /odo, /odo-history |
| Kiểm tra hạn bảo trì sau cập nhật ODO | services/maintenance.py |
| Giao diện quản lý phương tiện | templates/vehicles.html, static/js/vehicles.js |

## Giới hạn cần lưu ý
Module chưa có xác thực tài khoản và phân quyền theo vai trò. recorded_by được để trống cho tới khi tích hợp module đăng nhập chung của nhóm.
