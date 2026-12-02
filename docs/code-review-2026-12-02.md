# Báo cáo rà soát mã nguồn nhóm – 02/12/2026

## 1. Phạm vi và phương pháp

Rà soát các branch đang tồn tại trên GitHub tại thời điểm kiểm tra, đối chiếu với các GitHub Issue #6–#10 và stack nhóm đã thống nhất: **Python Flask + SQLite + HTML/CSS/JavaScript**.

Việc rà soát này là kiểm tra cấu trúc, nội dung file và luồng code qua GitHub. Không đồng nghĩa với việc đã chạy thủ công toàn bộ ứng dụng trên máy local.

## 2. Hiện trạng branch

| Branch | Nội dung quan sát được | Đánh giá |
|---|---|---|
| main | README gần như trống; có project Spring Boot/Thymeleaf trong `fleet-maintenance/`, bao gồm cả thư mục `target/` | Không khớp stack Flask đã thống nhất; không dùng làm nền tích hợp |
| feature/fleet-maintenance | Bản Spring Boot của giao diện đăng nhập/điều hướng theo vai trò; nhiều màn hình điều hướng tới placeholder; có file build `target/` | Chưa phải module nghiệp vụ hoàn chỉnh và lệch stack |
| feature/state-machine-topic5 | Hai tài liệu sequence/state machine ban đầu mô tả hệ thống Flash Sale E-commerce | Sai miền nghiệp vụ so với hệ thống quản lý và bảo trì phương tiện |
| feature/vehicle-maintenance-foundation | Flask app, schema SQLite, seed, API sự cố/vật tư, dashboard và test Issue #7 | Là nền Flask hiện có |
| feature/phuc-maintenance-flask | Bổ sung API/giao diện phiếu bảo trì, cảnh báo, tài liệu 3.3/3.4 và test | Đang được đề xuất qua PR #13 |

## 3. Đối chiếu phân công thành viên

| Issue | Thành viên | Phần code tìm thấy trong các branch hiện có | Kết luận |
|---|---|---|---|
| #6 | Hoàng Kỳ Anh | Chưa tìm thấy module Flask quản lý phương tiện, CRUD hoặc cập nhật ODO | Chưa có code để review/sửa |
| #7 | Điền Duy Khang | API sự cố và vật tư trong branch nền tảng Flask | Có code; đã bổ sung kiểm tra trạng thái, dữ liệu và liên kết phiếu |
| #8 | Nguyễn Bùi Khánh Hưng | Chưa tìm thấy module Flask tính hạn bảo trì và hoàn tất phiếu cập nhật lịch | Chưa có code để review/sửa |
| #9 | Võ Đại Phúc | Bản Spring Boot cũ chỉ có khung đăng nhập/điều hướng và placeholder; bản Flask được làm lại trong PR #13 | Bản Spring không phù hợp stack; bản Flask đang chờ review/merge |
| #10 | Đặng Văn Hưng | Chưa tìm thấy API/giao diện báo cáo thống kê và bộ test nghiệm thu riêng | Chưa có code để review/sửa |

## 4. Lỗi đã sửa trong nhánh Flask review

1. Bổ sung khóa ngoại từ phiếu bảo trì đến báo cáo sự cố.
2. Thêm unique partial index để một sự cố không bị liên kết với nhiều phiếu bảo trì.
3. Dùng giao dịch SQLite `BEGIN IMMEDIATE` khi chuyển trạng thái sự cố và tạo phiếu từ sự cố để hạn chế race condition.
4. Siết kiểm tra dữ liệu tạo phiếu: bắt buộc có hạng mục, số lượng vật tư phải là số nguyên không âm, chi phí phải hữu hạn và không âm, vật tư phải tồn tại và đang hoạt động.
5. Bổ sung test cho payload rỗng, số lượng thập phân, chi phí NaN và route giao diện/cảnh báo.
6. Cô lập cấu hình database trong test Issue #7 và khôi phục đường dẫn DB sau khi test kết thúc.
7. Thay hai tài liệu state machine/sequence không đúng miền Flash Sale bằng luồng phiếu bảo trì; ghi rõ cập nhật lịch tiếp theo sau khi hoàn thành vẫn cần tích hợp.

## 5. Các phần còn thiếu trước khi nghiệm thu tích hợp

- **Issue #6:** CRUD phương tiện, xem chi tiết/lọc trạng thái và cập nhật ODO với điều kiện ODO mới không nhỏ hơn ODO hiện tại.
- **Issue #8:** tính AVAILABLE/DUE_SOON/OVERDUE từ ODO/ngày; khi phiếu hoàn tất phải tính chi phí và cập nhật next_due_odo/next_due_date theo chu kỳ.
- **Issue #10:** báo cáo chi phí theo xe/tháng/năm, lịch sử bảo dưỡng và test case nghiệm thu với kết quả chạy thực tế.
- **Tích hợp:** xác nhận một schema chung, vai trò/quyền, người tạo/người duyệt/người thực hiện, và chạy end-to-end trên một database.
- **Repository hygiene:** không đưa thư mục build `target/` hoặc file database runtime vào Git.

## 6. Kết luận

Hiện chưa đủ căn cứ để kết luận toàn bộ code của cả năm thành viên đã được kiểm tra, vì các module thuộc Issue #6, #8 và #10 chưa có trong các branch được liệt kê. Các lỗi tìm thấy trong phần Flask hiện có đã được sửa trên branch review; không sửa trực tiếp `main` và không ghi đè branch gốc của thành viên.
