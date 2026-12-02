# CHƯƠNG 4 – KIỂM THỬ VÀ ĐÁNH GIÁ HỆ THỐNG

## 4.1. Môi trường kiểm thử

| Thành phần | Môi trường |
|---|---|
| Ngôn ngữ | Python 3 |
| Backend | Flask |
| Cơ sở dữ liệu | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Kiểm thử API | Flask test client, unittest |
| Lệnh kiểm thử | python -m unittest discover -s tests -v |

## 4.2. Bộ dữ liệu kiểm thử
Bộ kiểm thử tạo database SQLite tạm trong thư mục tạm, khởi tạo schema từ database/schema.sql và tự dọn sau khi chạy. Dữ liệu kiểm thử gồm phương tiện, lịch bảo trì, vật tư, phiếu bảo trì và lịch sử ODO. Không sử dụng dữ liệu cá nhân hoặc dữ liệu phương tiện thật.

## 4.3. Test case

| ID | Chức năng | Dữ liệu / thao tác | Kết quả mong đợi |
|---|---|---|---|
| TC-VEH-01 | Thêm phương tiện | Mã xe và biển số hợp lệ | HTTP 201, bản ghi được tạo |
| TC-VEH-02 | ODO âm | Gửi ODO = -1 | HTTP 400 |
| TC-VEH-03 | ODO giảm | ODO mới nhỏ hơn ODO hiện tại | HTTP 400, dữ liệu không đổi |
| TC-VEH-04 | ODO hợp lệ | ODO mới lớn hơn hiện tại | HTTP 200, lưu lịch sử |
| TC-SCH-01 | Sắp đến hạn | ODO nằm trong ngưỡng cảnh báo | DUE_SOON |
| TC-SCH-02 | Quá hạn | ODO đạt/vượt hạn | OVERDUE |
| TC-MNT-01 | Hoàn tất phiếu | Phiếu IN_PROGRESS | COMPLETED, ghi thời gian |
| TC-MNT-02 | Cập nhật lịch | Hoàn tất phiếu có chu kỳ ODO/ngày | Tính lại hạn kế tiếp |
| TC-RPT-01 | Tổng hợp | Gọi API summary | Trả số phiếu và tổng chi phí |
| TC-RPT-02 | Chi phí theo xe | Gọi API by-vehicle | Trả chi phí công, vật tư, tổng |
| TC-RPT-03 | Chi phí theo kỳ | Gọi API by-period | Trả số phiếu và chi phí theo tháng/năm |
| TC-RPT-04 | Lịch sử phương tiện | Gọi API vehicle-history | Trả lịch sử bảo dưỡng và sự cố |

## 4.4. Tự động hóa kiểm thử
Các bộ test được tổ chức trong thư mục tests/:
- test_issue7_api.py: sự cố và vật tư.
- test_maintenance_orders.py: tạo phiếu, chuyển trạng thái và tồn kho.
- test_missing_members_modules.py: phương tiện, ODO, hạn bảo trì, cập nhật lịch và báo cáo.

Chạy toàn bộ:
```bash
python -m unittest discover -s tests -v
```

## 4.5. Kết quả thực nghiệm

**Trạng thái hiện tại: chưa ghi nhận kết quả chạy trên môi trường tích hợp.** Các test case và lệnh kiểm thử đã được chuẩn bị; cần chạy workflow GitHub Actions hoặc chạy local sau khi các commit được đẩy lên để điền số test Passed/Failed và lưu ảnh chụp kết quả. Không sử dụng kết quả giả định thay cho kết quả thực tế.

| Nội dung cần ghi nhận | Kết quả |
|---|---|
| Tổng số test | Chờ chạy |
| Passed | Chờ chạy |
| Failed | Chờ chạy |
| Thời gian thực thi | Chờ chạy |
| Ảnh chụp CI / terminal | Bổ sung sau khi chạy |

## 4.6. Đánh giá và hướng phát triển
Phạm vi code hiện tại bao gồm quản lý phương tiện, cập nhật ODO, lịch bảo trì, phiếu bảo trì, sự cố, vật tư và báo cáo chi phí. Trước nghiệm thu cần kiểm thử end-to-end trên một database dùng chung, xác thực quyền theo vai trò, kiểm tra dữ liệu đầu vào và đối chiếu báo cáo với dữ liệu phiếu đã hoàn tất.

Hướng phát triển:
- Hoàn thiện xác thực và phân quyền người dùng.
- Bổ sung nhật ký người tạo, người duyệt và người thực hiện.
- Bổ sung xuất báo cáo Excel/PDF.
- Bổ sung biểu đồ trực quan và cảnh báo tự động.
- Bổ sung kiểm thử tải và kiểm thử bảo mật.
