# Hệ thống quản lý và bảo trì phương tiện

Ứng dụng web quản lý phương tiện, số ODO, lịch bảo trì, phiếu bảo trì, sự cố và vật tư phụ tùng.

## Công nghệ

- Python 3.10+
- Flask
- SQLite
- HTML, CSS, JavaScript

## Cấu trúc hiện tại

```text
Group01_Topic5/
├── app.py
├── requirements.txt
├── database/
│   ├── db.py
│   └── schema.sql
├── instance/                 # Tự tạo khi khởi tạo database
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Chạy dự án trên macOS / Linux

### 1. Clone và chuyển sang branch nền tảng

```bash
git clone https://github.com/Alex267bin/Group01_Topic5.git
cd Group01_Topic5
git checkout feature/vehicle-maintenance-foundation
```

### 2. Tạo môi trường Python

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Khởi tạo SQLite

```bash
python -m database.db
python -m database.seed
```

Database được tạo tại `instance/vehicle_maintenance.db`. Lệnh seed thêm dữ liệu minh họa giả định để kiểm tra dashboard; có thể chạy lại mà không tạo bản ghi trùng.

### 4. Chạy Flask

```bash
flask --app app run --debug
```

Mở trình duyệt tại http://127.0.0.1:5000.

## API nền tảng

| Method | Endpoint | Mục đích |
|---|---|---|
| GET | `/api/health` | Kiểm tra trạng thái ứng dụng |
| GET | `/api/dashboard` | Lấy số liệu tổng quan |

## Quy ước trạng thái

- Phương tiện: `AVAILABLE`, `MAINTENANCE`, `INACTIVE`.
- Hạn bảo trì: `AVAILABLE`, `DUE_SOON`, `OVERDUE`.
- Phiếu bảo trì: `PENDING`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`.
- Báo cáo sự cố: `OPEN`, `PROCESSING`, `RESOLVED`.

## Tiến độ

Đây là nhánh nền tảng ban đầu. Schema SQLite, Flask app, dashboard và hai API kiểm tra/tổng quan đã được tạo. Các API nghiệp vụ và dữ liệu mẫu sẽ được bổ sung theo từng GitHub Issue.

## Quy trình đóng góp

1. Tạo branch riêng từ nhánh nền tảng hoặc nhánh tích hợp đã thống nhất.
2. Không sửa trực tiếp `main`.
3. Tạo Pull Request, mô tả Issue liên quan và kết quả kiểm thử.
4. Chỉ merge sau khi kiểm tra tích hợp.


## Module Issue #7 – Sự cố và vật tư phụ tùng

### Giao diện
- Báo cáo sự cố: `/incidents`
- Danh mục vật tư: `/spare-parts`

### API sự cố
- `GET /api/incidents`: danh sách sự cố; hỗ trợ lọc `?status=OPEN`.
- `POST /api/incidents`: tạo báo cáo sự cố.
- `PATCH /api/incidents/{id}/status`: chuyển trạng thái tuần tự `OPEN → PROCESSING → RESOLVED`.
- `POST /api/incidents/{id}/maintenance-order`: tạo phiếu bảo trì liên kết với sự cố; mỗi sự cố chỉ tạo một phiếu từ endpoint này.

### API vật tư
- `GET /api/spare-parts?q=...`: tra cứu danh mục.
- `POST /api/spare-parts`: thêm vật tư.
- `PUT /api/spare-parts/{id}`: cập nhật thông tin và đơn giá.
- `DELETE /api/spare-parts/{id}`: ngừng sử dụng vật tư (xóa mềm).

### Kiểm thử
Chạy bộ kiểm thử API Issue #7 bằng:
```bash
python -m unittest discover -s tests -v
```

### Tài liệu mô hình
Sơ đồ Use Case, Activity và Sequence: `docs/vehicle-maintenance/part-2-diagrams.md`.


## Module Issue #9 – Phiếu bảo trì, giao diện và mã nguồn

### Giao diện
- Tổng quan: /
- Báo cáo sự cố: /incidents
- Danh mục vật tư: /spare-parts
- Phiếu bảo trì và cảnh báo: /maintenance-orders

### API phiếu bảo trì
- GET /api/maintenance-orders: danh sách phiếu, kèm hạng mục và vật tư.
- GET /api/maintenance-orders/options: danh sách phương tiện và vật tư đang hoạt động cho biểu mẫu.
- POST /api/maintenance-orders: tạo phiếu PENDING, nhận danh sách hạng mục.
- PATCH /api/maintenance-orders/{id}/status: duyệt/bắt đầu, hoàn thành hoặc hủy phiếu.
- GET /api/maintenance-alerts: trả về phương tiện sắp đến hạn hoặc quá hạn theo ODO/ngày.

### Quy tắc nghiệp vụ
- PENDING → IN_PROGRESS → COMPLETED.
- PENDING hoặc IN_PROGRESS có thể chuyển sang CANCELLED.
- Khi duyệt, hệ thống kiểm tra tồn kho và trừ số lượng vật tư trong giao dịch SQLite.
- Nếu hủy phiếu đang thực hiện, số lượng vật tư đã xuất được hoàn lại.
- Đơn giá vật tư được lấy từ cơ sở dữ liệu; tổng chi phí được tính từ chi phí công và vật tư.

### Chạy kiểm thử
```bash
python -m unittest discover -s tests -v
```

Tài liệu thuyết minh giao diện và mã nguồn: docs/vehicle-maintenance/part-3-3-3-4.md.

### Chạy đúng branch Issue #9
```bash
git fetch origin
git checkout feature/phuc-maintenance-flask
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m database.db
python -m database.seed
flask --app app run --debug
```

Mở http://127.0.0.1:5000/maintenance-orders để thao tác phiếu bảo trì.
