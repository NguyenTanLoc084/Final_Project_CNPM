# ARENA - Quản lý giải đấu Liên Quân Mobile sinh viên (HCMUE)

Phần mềm web quản lý giải đấu Liên Quân Mobile cấp trường, xây dựng bằng **Python 3.11+ · Flask 3 · SQL Server (`pyodbc`) · Jinja2 · scikit-learn**.

## Những thay đổi & nâng cấp so với bản cũ (ARENA 2.1)

| Hạng mục | Bản cũ (ARENA 2.1) | Bản hiện tại |
|---|---|---|
| **Cơ sở dữ liệu** | Chỉ chạy SQLite (`instance/arena.sqlite3`) | Mặc định chạy trực tiếp trên **SQL Server** (`localhost`, CSDL `ARENA`, 21 bảng T-SQL `NVARCHAR` trong `app/schema_mssql.sql`), mở xem và chỉnh sửa trực tiếp bằng SSMS. *(Vẫn giữ SQLite cho bộ kiểm thử độc lập.)* |
| **Phạm vi chức năng** | Dàn trải nhiều trang phụ (Thông báo, Nhật ký, 6 tab giải đấu) | Tinh gọn xoay quanh **4 chức năng chính**; bổ sung **Danh sách đội tuyển (`/teams`, ẩn MSSV)** và **Trận phân công trọng tài (`/my-matches`)**; lược bỏ trang phụ thừa (`/notifications`, `/audit`). |
| **Giao diện** | Sidebar tối màu, nhiều hiệu ứng gradient, nhiều file CSS/JS chồng chéo | Tối giản, nền sáng mặc định (có nút đổi Tối/Sáng), thanh menu ngang trên cùng, gộp gọn còn 2 tệp `style.css` và `app.js`, cố định hàng tiêu đề bảng khi cuộn. |
| **Tổng kết ván đấu** | Bảng văn bản đơn giản | **Bảng tổng kết 5v5 kiểu Liên Quân Mobile** (Đội Xanh vs Đội Đỏ, ảnh chân dung tướng `72×72px`, điểm đánh giá, huy hiệu **MVP** mỗi bên, K/D/A, vàng và thanh tướng bị cấm). |
| **Danh mục & Thống kê tướng** | 10 tướng dạng chữ, chưa có lượt cấm | Đủ **130 tướng Liên Quân Mobile kèm ảnh chân dung lưu cục bộ** (`app/static/heroes/`), thêm bảng `bans` lưu lượt cấm và trang **Thống kê tướng (`/heroes`)** (Tỉ lệ chọn · Tỉ lệ cấm · Hiện diện · Tỉ lệ thắng · KDA TB). |
| **Tích hợp Học máy (AI)** | Chưa có | Thêm `app/ml/` gồm 2 mô hình `scikit-learn`: **Dự đoán tỷ lệ thắng trận** (`LogisticRegression`, Accuracy 77.9%) và **Phát hiện bất thường KDA/Vàng** (`LocalOutlierFactor`, F1 96.8%). |
| **Dữ liệu mẫu** | 4 đội, tên giả `Sinh viên mẫu 1`, 1 khoa | Dữ liệu chuẩn **22 khoa/bộ môn ĐH Sư phạm TP.HCM (HCMUE)**; bổ sung script `app/seed_large.py` sinh **30 đội tuyển, 184 tuyển thủ, 121 trận đấu, 256 ván**. |
| **Cấu trúc & Kiểm thử** | `tournament.py`, `team.py`, 56 test | Đổi tên rõ nghĩa (`events.py`, `teams.py`, `Chay_ARENA.bat`), tách `cli.py`, mở rộng lên **66 test pass**. |

## 4 chức năng chính

1. **Tài khoản, Hồ sơ & Đội tuyển:** Đăng ký/đăng nhập, hồ sơ sinh viên (MSSV & Ingame ID duy nhất), danh sách đội tuyển công khai (`/teams`), lập đội và mời/duyệt thành viên (`/my-team`).
2. **Giải đấu & Đăng ký / Duyệt hồ sơ:** BTC tạo/sửa giải, mở/khóa đăng ký; đội trưởng chọn **5 chính + 0–2 dự bị** (`/events/<id>/register`); BTC kiểm tra MSSV và duyệt/từ chối hồ sơ.
3. **Xếp lịch, Nhánh đấu & Kết quả ván / KDA:** Tự động xếp lịch **Loại trực tiếp** hoặc **Vòng tròn**; trọng tài/BTC vào `/my-matches` và `/matches/<id>` nhập K/D/A 10 tuyển thủ, tướng bị cấm, kiểm tra bất thường bằng AI và đối soát chéo Kills/Deaths.
4. **Tra cứu công khai, Xếp hạng, Thống kê 130 tướng & Tổng kết thưởng:** Xem lịch/nhánh/tỷ số đồng bộ mỗi 8 giây (ẩn MSSV), bảng tổng kết 5v5 kiểu Liên Quân, trang thống kê 130 tướng (`/heroes`), bảng xếp hạng, KDA tổng, chia thưởng đồng hạng và xuất CSV / in PDF.

## Hướng dẫn cài đặt và chạy cho nhóm (Windows)

1. Cài **Python 3.11+** (tích *Add Python to PATH*) và chạy **SQL Server** (`localhost`, Windows Authentication, có *ODBC Driver 18 for SQL Server*).
2. Nhấp đúp **`Chay_ARENA.bat`**. Lần đầu script sẽ tự tạo `.venv`, cài thư viện trong `requirements.txt`, tạo CSDL `ARENA` trên SQL Server kèm dữ liệu mẫu cơ bản và mở **http://127.0.0.1:5000** (tự chuyển cổng `5001` nếu `5000` đang bận).
3. *(Tùy chọn)* Nạp bộ dữ liệu lớn **30 đội · 22 khoa HCMUE · 121 trận đấu** vào SQL Server `ARENA`:
   ```powershell
   .venv\Scripts\python.exe -m app.seed_large
   ```
4. *(Tùy chọn)* Huấn luyện lại 2 mô hình Học máy và xem chỉ số đánh giá:
   ```powershell
   .venv\Scripts\python.exe -m app.ml.train
   ```
5. Nếu dùng tên SQL Server hoặc tài khoản SQL khác, đặt biến môi trường trước khi chạy (`MSSQL_SERVER`, `MSSQL_DATABASE`, `MSSQL_USER`, `MSSQL_PASSWORD`; hoặc đặt `DB_BACKEND=sqlite` nếu máy chưa cài SQL Server).

## Tài khoản mẫu (mật khẩu chung: `Arena@2026`)

| Tên đăng nhập | Vai trò | Phạm vi |
|---|---|---|
| `admin` | Quản trị | Tài khoản (vai trò/khóa), danh mục 22 Khoa, Lớp, 130 Tướng |
| `btc` | Ban tổ chức | Tạo/sửa giải, duyệt hồ sơ, xếp lịch, nhập ngoại lệ K/D, chốt thưởng |
| `trongtai` | Trọng tài | Xem `/my-matches`, bắt đầu trận, nhập kết quả ván & KDA |
| `doitruong1` … `doitruong4` | Đội trưởng | Quản lý đội, mời thành viên, đăng ký/rút hồ sơ giải |
| `sv02` … `sv07` | Sinh viên | Xem đội, phản hồi lời mời, cập nhật hồ sơ cá nhân |

## Hướng dẫn chạy thử nhanh

1. **Hồ sơ & Đội tuyển:** Đăng nhập `doitruong1` → vào **Hồ sơ** (`/profile`) và **Đội của tôi** (`/my-team`) để xem thành viên, mời bằng MSSV; vào **Đội tuyển** (`/teams`) kiểm tra tìm kiếm không dấu và ẩn MSSV.
2. **Đăng ký & Duyệt hồ sơ:** Dùng `doitruong1` mở giải *Freshman Open* → **Đăng ký đội tuyển** (chọn 5 chính + 0–2 dự bị). Đăng nhập `btc` → mở **Việc cần xử lý** → tab **Đội tham dự** để duyệt hoặc từ chối kèm lý do.
3. **Xếp lịch, Nhập KDA & Học máy:** Dùng `btc` mở giải *HCMUE Campus Cup* → **Tạo lịch và nhánh đấu** → **Bắt đầu giải**. Dùng `trongtai` mở **Trận phân công** (`/my-matches`) → vào `/matches/1` xem **Dự đoán tỷ lệ thắng (Học máy)**, thử nhập Vàng `85000` rồi bấm **Kiểm tra bất thường (AI)**, xem **Bảng tổng kết 5v5 kiểu Liên Quân**.
4. **Tra cứu, 130 Tướng & Báo cáo:** Đăng xuất → mở **Tướng** (`/heroes`) lọc theo giải, tìm tên tướng và sắp xếp tỉ lệ chọn/cấm/thắng; mở **Báo cáo & KDA** (`/events/4/report`) để xuất **CSV** hoặc **In / Lưu PDF**.

## Cấu trúc thư mục

```text
ARENA/
├── Chay_ARENA.bat            # Nhấp đúp để chạy trên Windows
├── run.py                    # Điểm khởi chạy máy chủ
├── requirements.txt          # Flask, pyodbc, tzdata, scikit-learn, joblib
├── requirements-dev.txt      # Thêm pytest
├── README.md
├── app/
│   ├── __init__.py           # Khởi tạo Flask, bảo mật, bộ lọc ảnh tướng
│   ├── db.py                 # Kết nối SQL Server (mặc định) / SQLite
│   ├── common.py             # Kiểm tra nghiệp vụ, phân quyền, giờ UTC+7
│   ├── cli.py                # Lệnh init-admin, init-demo, backup
│   ├── auth.py  teams.py  events.py  matches.py  reports.py  admin.py
│   ├── schema_mssql.sql      # Lược đồ 21 bảng SQL Server
│   ├── schema.sql            # Lược đồ SQLite (dùng cho pytest)
│   ├── seed.py               # Dữ liệu mẫu cơ bản
│   ├── seed_large.py         # Dữ liệu lớn 30 đội, 22 khoa HCMUE, 121 trận
│   ├── data/                 # heroes_catalog.json (130 tướng chính thức)
│   ├── ml/                   # train.py, predictor.py, models/*.joblib
│   ├── static/               # style.css, app.js, heroes/ (130 ảnh tướng)
│   └── templates/            # layout.html, error.html và các trang theo nhóm
└── tests/                    # 66 kiểm thử tự động (pytest)
```

## Chạy kiểm thử tự động

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```
