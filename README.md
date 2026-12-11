# ARENA - Quản lý giải đấu Liên Quân Mobile sinh viên

Phần mềm web quản lý giải đấu Liên Quân Mobile cấp trường, viết bằng **Python 3.11+ · Flask 3 · SQL Server (`pyodbc`) · Jinja2**.

## 4 chức năng chính

1. **Tài khoản, Hồ sơ & Đội tuyển:** Đăng ký/đăng nhập, hồ sơ sinh viên (MSSV & Ingame ID duy nhất), danh sách đội tuyển công khai (`/teams`), lập đội và mời/duyệt thành viên (`/my-team`).
2. **Giải đấu & Đăng ký / Duyệt hồ sơ:** BTC tạo/sửa giải, mở/khóa đăng ký; đội trưởng chọn **5 chính + 0–2 dự bị** (`/events/<id>/register`); BTC kiểm tra MSSV và duyệt/từ chối hồ sơ.
3. **Xếp lịch, Nhánh đấu & Kết quả ván / KDA:** Tự động xếp lịch **Loại trực tiếp** hoặc **Vòng tròn**; trọng tài/BTC vào `/my-matches` và `/matches/<id>` nhập K/D/A 10 tuyển thủ kèm đối soát chéo Kills/Deaths.
4. **Tra cứu công khai, Xếp hạng & Tổng kết thưởng:** Xem lịch/nhánh/tỷ số đồng bộ mỗi 8 giây (ẩn MSSV), tính bảng xếp hạng và KDA tổng, chia thưởng đồng hạng không vượt quỹ, chốt giải và xuất CSV / in PDF.

## Cách chạy (Windows)

1. Cài **Python 3.11+** và chạy **SQL Server** (`localhost`, Windows Authentication).
2. Nhấp đúp **`Chay_ARENA.bat`**.
3. Trình duyệt tự mở tại **http://127.0.0.1:5000** (CSDL `ARENA` và 20 bảng được tạo tự động từ `app/schema_mssql.sql`, có thể mở trực tiếp trong SSMS để xem và chỉnh sửa).

### Tài khoản mẫu (mật khẩu chung: `Arena@2026`)

| Tên đăng nhập | Vai trò |
|---|---|
| `admin` | Quản trị (tài khoản, danh mục Khoa/Lớp/Tướng) |
| `btc` | Ban tổ chức (tạo giải, duyệt hồ sơ, xếp lịch, chốt giải) |
| `trongtai` | Trọng tài (nhập kết quả trận được phân công) |
| `doitruong1` … `doitruong4` | Đội trưởng các đội tuyển |
| `sv02` … `sv07` | Thành viên đội 1 |

## Cấu trúc thư mục

```text
ARENA/
├── Chay_ARENA.bat            # Nhấp đúp để chạy trên Windows
├── run.py                    # Điểm khởi chạy máy chủ
├── requirements.txt          # Flask, pyodbc, tzdata
├── requirements-dev.txt      # Thêm pytest
├── README.md
├── app/
│   ├── __init__.py           # Khởi tạo Flask và bảo mật
│   ├── db.py                 # Kết nối SQL Server (mặc định) / SQLite
│   ├── common.py             # Kiểm tra nghiệp vụ, phân quyền, giờ UTC+7
│   ├── cli.py                # Lệnh init-admin, init-demo, backup
│   ├── auth.py  teams.py  events.py  matches.py  reports.py  admin.py
│   ├── schema_mssql.sql      # Lược đồ 20 bảng SQL Server
│   ├── schema.sql            # Lược đồ SQLite (dùng khi chạy pytest)
│   ├── seed.py               # Dữ liệu mẫu
│   ├── static/               # style.css, app.js
│   └── templates/            # layout.html, error.html và các trang theo nhóm
└── tests/                    # Kiểm thử tự động (pytest)
```

## Chạy kiểm thử

```powershell
.venv\Scripts\python.exe -m pytest -q
```
