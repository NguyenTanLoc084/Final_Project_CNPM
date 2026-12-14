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

## Hướng dẫn chạy thử 4 chức năng chính

### 1. Tài khoản, Hồ sơ & Đội tuyển
1. Nhấn **Đăng ký** trên thanh menu để tạo tài khoản sinh viên mới (nhập MSSV, Ingame ID chưa trùng, lớp và mật khẩu 8–128 ký tự), hoặc nhấn **Đăng nhập** với `doitruong1` / `Arena@2026`.
2. Mở mục **Hồ sơ** (`/profile`) để xem/sửa họ tên, IGN, Ingame ID (nếu sinh viên đang giữ chỗ giải, hệ thống sẽ chặn đổi Ingame ID).
3. Mở mục **Đội của tôi** (`/my-team`):
   - Nếu là tài khoản mới chưa có đội: điền tên đội, viết tắt rồi bấm **Tạo đội**.
   - Nếu là đội trưởng (`doitruong1`): xem danh sách thành viên, nhập MSSV để gửi lời mời, hoặc giao đội trưởng / xóa thành viên (bị khóa khi đội có hồ sơ giải chưa kết thúc).
4. Mở mục **Đội tuyển** (`/teams`) để xem danh sách đội công khai, tìm kiếm tên đội không dấu và kiểm tra ẩn hoàn toàn MSSV.

### 2. Quản lý Giải đấu & Đăng ký / Duyệt hồ sơ
1. **Đội trưởng nộp hồ sơ:** Đăng nhập `doitruong1` → ở trang chủ chọn giải **Freshman Open · Chào tân sinh viên** (đang *Mở đăng ký*) → bấm **Đăng ký đội tuyển** → chọn đúng **5 đánh chính + 0–2 dự bị** → bấm **Gửi hồ sơ đến BTC**.
2. **BTC tạo giải & duyệt hồ sơ:** Đăng xuất, đăng nhập `btc` / `Arena@2026`:
   - Vào **Tạo giải** (`/events/new`) để tạo giải nháp mới, chỉnh sửa điều lệ hoặc chuyển sang *Mở đăng ký*.
   - Ở khối **Việc cần xử lý** trên trang chủ, mở **Cúp Câu lạc bộ Mở rộng** (hoặc **Freshman Open**) → tab **Đội tham dự** → xem đội hình kèm MSSV → bấm **Duyệt hồ sơ** hoặc nhập lý do rồi bấm **Từ chối**.
   - Khi đã duyệt xong, bấm **Khóa đăng ký** trên thanh điều hành giải.

### 3. Xếp lịch, Nhánh đấu & Nhập kết quả ván / KDA
1. **BTC xếp lịch:** Đăng nhập `btc` → mở giải **HCMUE Campus Cup** (đang *Đã khóa đăng ký*, 4 đội đã duyệt) → tại tab **Lịch & Nhánh đấu**, chọn giờ trận đầu (sau giờ đóng đăng ký), chọn Bo3/Bo5, chọn trọng tài `trongtai` → bấm **Tạo lịch và nhánh đấu** → bấm **Bắt đầu giải**.
2. **Trọng tài nhập kết quả ván & KDA:** Đăng xuất, đăng nhập `trongtai` / `Arena@2026`:
   - Mở **Trận phân công** (`/my-matches`) để xem các trận gom theo *Đang diễn ra / Sắp tới / Đã xong*.
   - Mở trận đang diễn ra của giải **Student League · Mùa thu** (`/matches/1`): chọn đội thắng ván, thời lượng, giữ đúng **10 người ra sân** (5 người/đội, có thể bỏ chọn chính và chọn dự bị thay vào), chọn tướng và nhập K/D/A, vàng.
   - Thử nhập lệch tổng Kills/Deaths giữa 2 đội → hệ thống cảnh báo ngay trên trang và chặn trọng tài lưu (chỉ `btc` mới được lưu ngoại lệ kèm lý do ≥ 5 ký tự). Nhập đúng K/D khớp rồi bấm **Lưu kết quả ván** (hoặc `Ctrl + Enter`) để hệ thống tự tính tỷ số và chốt trận / đẩy đội thắng lên nhánh kế.

### 4. Tra cứu công khai, Xếp hạng & Tổng kết thưởng
1. **Tra cứu công khai (không cần đăng nhập):** Đăng xuất → ở trang chủ tìm giải không dấu (ví dụ gõ `mua xuan`) và lọc theo trạng thái; mở **Giải Mùa Xuân HCMUE 2026** xem **Lịch & Nhánh đấu** (tự đồng bộ mỗi 8 giây) và **Xếp hạng & Thưởng** (ẩn hoàn toàn MSSV).
2. **Báo cáo KDA, xuất CSV & in PDF:** Từ trang chi tiết giải, bấm **Báo cáo & KDA** (`/events/4/report`) để xem bảng xếp hạng, chỉ số KDA tổng (bấm tiêu đề cột để sắp xếp), bấm **Xuất CSV** hoặc **In / Lưu PDF**.
3. **BTC chốt giải:** Khi tất cả trận của một giải đang thi đấu đã kết thúc, đăng nhập `btc` → mở tab **Xếp hạng & Thưởng** → nhập căn cứ đồng hạng (nếu có) và bấm **Chốt kết quả giải đấu** để khóa thứ hạng và tiền thưởng.

## 2 mô hình Học máy tích hợp (`app/ml/`)

- **Dự đoán tỷ lệ thắng trận (`win_model.joblib` — Logistic Regression):** hiển thị xác suất thắng của 2 đội cùng các yếu tố chính ngay trên trang chi tiết trận (`/matches/<id>`).
- **Phát hiện bất thường KDA/Vàng (`anomaly_model.joblib` — Local Outlier Factor):** bấm nút **Kiểm tra bất thường (AI)** trên biểu mẫu nhập kết quả ván để phát hiện số liệu gõ nhầm (ví dụ vàng/phút hoặc Kills quá cao so với thời lượng ván).

Huấn luyện lại mô hình và xem chỉ số đánh giá (Accuracy, ROC-AUC, Precision, Recall):

```powershell
.venv\Scripts\python.exe -m app.ml.train
```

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
│   ├── ml/                   # train.py, predictor.py, models/*.joblib
│   ├── static/               # style.css, app.js
│   └── templates/            # layout.html, error.html và các trang theo nhóm
└── tests/                    # Kiểm thử tự động (pytest)
```

## Chạy kiểm thử

```powershell
.venv\Scripts\python.exe -m pytest -q
```
