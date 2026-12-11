# ARENA — Quản lý giải đấu Liên Quân Mobile sinh viên

Phần mềm web quản lý giải đấu Liên Quân Mobile cấp trường (đồ án Nhập môn Công nghệ phần mềm, ĐH Sư phạm TP.HCM).  
Xây dựng bằng **Python 3.11+ · Flask 3 · SQL Server (`pyodbc`) · Jinja2**, chạy hoàn toàn ngoại tuyến sau lần cài thư viện đầu tiên (không build step, không CDN).  
Hỗ trợ 4 vai trò (Quản trị, Ban tổ chức, Trọng tài, Sinh viên/Đội trưởng), xoay quanh **4 chức năng chính** và lưu trữ trực tiếp trên **SQL Server** (`localhost`, CSDL `ARENA`).

## 4 chức năng chính

1. **Tài khoản, Hồ sơ & Đội tuyển:** Đăng ký/đăng nhập, hồ sơ sinh viên (MSSV & Ingame ID duy nhất), danh sách đội tuyển công khai (`/teams`), lập đội và mời/duyệt thành viên (`/my-team`).
2. **Giải đấu & Đăng ký / Duyệt hồ sơ:** BTC tạo/sửa giải, mở/khóa đăng ký; đội trưởng chốt **5 chính + 0–2 dự bị** (`/events/<id>/register`); BTC kiểm tra MSSV và duyệt/từ chối hồ sơ.
3. **Xếp lịch, Nhánh đấu & Kết quả ván / KDA:** Tự động xếp lịch **Loại trực tiếp** (vẽ nhánh + tự đẩy đội thắng) hoặc **Vòng tròn**; trọng tài/BTC vào `/my-matches` và `/matches/<id>` nhập K/D/A 10 tuyển thủ kèm đối soát chéo Kills/Deaths.
4. **Tra cứu công khai, Xếp hạng & Tổng kết thưởng:** Xem lịch/nhánh/tỷ số đồng bộ mỗi 8 giây (ẩn MSSV), tính bảng xếp hạng và KDA tổng, chia thưởng đồng hạng không vượt quỹ, chốt giải và xuất CSV / in PDF.

## Chạy nhanh (3 bước)

1. Cài **Python 3.11 trở lên** (trên Windows nhớ tích chọn *Add Python to PATH*).
2. Chạy script khởi động:
   - **Windows:** nhấp đúp tệp `Chay_ARENA.bat`
   - **macOS / Linux:** mở terminal tại thư mục `ARENA/` và chạy `bash chay_arena.sh`
3. Trình duyệt tự mở tại **http://127.0.0.1:5000** (tự chuyển sang cổng `5001` nếu `5000` đang bận). Dừng máy chủ bằng `Ctrl+C`.

> Lần chạy đầu cần kết nối Internet để tạo `.venv` và cài `Flask`, `pyodbc`, `tzdata`. Ứng dụng mặc định kết nối **SQL Server trên `localhost`** (Windows Authentication, CSDL `ARENA`), tự tạo CSDL và 20 bảng từ `app/schema_mssql.sql`. Bạn có thể mở **SSMS** xem và chỉnh sửa trực tiếp dữ liệu trên CSDL `ARENA`.

### Cấu hình kết nối SQL Server (tùy chọn)

Mặc định không cần cấu hình nếu máy đang chạy `MSSQLSERVER` (`localhost`) với Windows Authentication. Nếu dùng server hoặc tài khoản SQL khác, đặt các biến môi trường trước khi chạy:

```powershell
$env:MSSQL_SERVER   = "localhost"           # hoặc .\SQLEXPRESS
$env:MSSQL_DATABASE = "ARENA"
$env:MSSQL_DRIVER   = "ODBC Driver 18 for SQL Server"
# Tùy chọn nếu dùng SQL Server Authentication thay cho Windows Auth:
# $env:MSSQL_USER     = "sa"
# $env:MSSQL_PASSWORD = "MatKhauCuaBan"
# (Muốn chạy tạm bằng SQLite không cần SQL Server: $env:DB_BACKEND = "sqlite")
```

## Tài khoản DEMO

Mật khẩu chung: **`Arena@2026`** (dữ liệu giả phục vụ trình diễn).

| Tên đăng nhập | Vai trò | Phạm vi sử dụng |
|---|---|---|
| `admin` | Quản trị | Quản lý tài khoản (vai trò/khóa) và danh mục Khoa/Lớp/Tướng |
| `btc` | Ban tổ chức | Tạo/sửa giải, duyệt hồ sơ, xếp lịch, nhập/sửa kết quả (gồm ngoại lệ K/D), chốt giải |
| `trongtai` | Trọng tài | Xem trận được phân công (`/my-matches`), bắt đầu trận, nhập kết quả ván & KDA |
| `doitruong1` … `doitruong4` | Sinh viên (Đội trưởng) | Quản lý đội, mời thành viên, đăng ký/rút hồ sơ giải (5 chính + 0–2 dự bị) |
| `sv02` … `sv07` | Sinh viên (Thành viên) | Xem đội, phản hồi lời mời, cập nhật hồ sơ cá nhân |

## Cấu trúc thư mục

```text
ARENA/
├── Chay_ARENA.bat            # Khởi chạy nhanh trên Windows
├── chay_arena.sh             # Khởi chạy nhanh trên macOS/Linux
├── requirements.txt          # Flask, pyodbc, tzdata
├── requirements-dev.txt      # Thêm pytest cho kiểm thử
├── run.py                    # Khởi chạy máy chủ & điều phối lệnh CLI
├── app/
│   ├── __init__.py           # Khởi tạo Flask, CSP/bảo mật, bộ lọc Jinja
│   ├── db.py                 # Kết nối SQL Server (mặc định) / SQLite, transaction, audit
│   ├── schema_mssql.sql      # Lược đồ 20 bảng SQL Server (T-SQL, NVARCHAR)
│   ├── schema.sql            # Lược đồ SQLite (dùng cho kiểm thử nhanh)
│   ├── seed.py               # Dữ liệu mẫu idempotent
│   ├── cli.py                # Lệnh init-admin, backup, init-demo
│   ├── common.py             # BusinessError, phân quyền, múi giờ UTC+7
│   ├── auth.py  teams.py  events.py  matches.py  reports.py  admin.py
│   ├── templates/            # layout.html, components/, public/, account/, team/, manage/, admin/
│   └── static/               # css/, js/, img/, fonts/ (Be Vietnam Pro tự lưu)
├── tests/                    # Kiểm thử tự động pytest và smoke E2E tùy chọn
└── docs/
    ├── BAO_CAO_DOI_CHIEU.md  # Đối chiếu 34 màn hình (UI01–UI34) & khác biệt báo cáo/mã
    └── anh-giao-dien/        # Ảnh chụp thực tế các màn hình chính
```

## Kiểm thử & Lệnh quản trị

```bash
# Cài công cụ kiểm thử và chạy toàn bộ test (dùng CSDL tạm, không ảnh hưởng dữ liệu thật)
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m pytest -q

# Khởi tạo quản trị viên trên CSDL trống (không nạp dữ liệu demo)
.venv/Scripts/python.exe run.py init-admin

# Sao lưu CSDL SQLite an toàn sang tệp mới
.venv/Scripts/python.exe run.py backup backup-arena.sqlite3
```

*(Trên macOS/Linux thay `.venv/Scripts/python.exe` bằng `.venv/bin/python`. Kiểm thử E2E tùy chọn bằng Playwright nằm tại `tests/e2e/browser_smoke.cjs`.)*

## Gặp lỗi thường gặp

- **Không tìm thấy Python 3.11+:** cài lại Python từ python.org và tích *Add Python to PATH*, sau đó mở lại `Chay_ARENA.bat`.
- **Cổng 5000 đang bận:** script khởi động tự chuyển sang cổng `5001`, hoặc chạy thủ công `python run.py --demo --port 5002`.
- **Lỗi cài thư viện lần đầu:** cần có kết nối Internet cho lần chạy đầu tiên để tải `Flask` và `tzdata`; các lần sau chạy hoàn toàn offline.

## Phạm vi triển khai

Ứng dụng phục vụ vận hành cục bộ trên SQLite (theo đối chiếu Bảng 12 trong `docs/BAO_CAO_DOI_CHIEU.md`). Chưa tích hợp tải ảnh logo (dùng avatar sinh từ tên viết tắt), gửi email, kết nối API trực tiếp từ game hay máy chủ triển khai công cộng.
