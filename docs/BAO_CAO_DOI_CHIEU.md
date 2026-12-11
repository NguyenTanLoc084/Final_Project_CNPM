# Báo cáo đối chiếu đặc tả và mã nguồn ARENA

Tài liệu này đối chiếu 34 màn hình (UI01–UI34), cơ sở dữ liệu (Bảng 12) và các hạng mục bổ sung giữa *Báo cáo tiến độ lần 1* và mã nguồn thực tế trong thư mục `ARENA/`.

## 1. Bảng đối chiếu 34 màn hình (UI01–UI34)

| Mã | Tên màn hình | Vai trò | Route | Template | Trạng thái |
|---|---|---|---|---|---|
| UI01 | Trang chủ | Công khai | `GET /` | `public/home.html` | Đã hoàn thiện |
| UI02 | Danh sách giải đấu | Công khai | `GET /` | `public/home.html` | Đã hoàn thiện (tìm không dấu + lọc trạng thái) |
| UI03 | Chi tiết giải đấu | Công khai | `GET /events/<eid>` | `public/event.html` | Đã hoàn thiện (thanh tiến trình + 6 tab) |
| UI04 | Lịch thi đấu | Công khai | `GET /events/<eid>#schedule` | `public/event.html` | Đã tách tab riêng, đồng bộ 8 giây |
| UI05 | Sơ đồ nhánh đấu | Công khai | `GET /events/<eid>#bracket` | `public/event.html` | Đã tách tab riêng, vẽ nhánh có đường nối |
| UI06 | Bảng xếp hạng | Công khai | `GET /events/<eid>/report` | `public/report.html` | Đã hoàn thiện (sắp xếp, xuất CSV, in PDF) |
| UI07 | Thống kê KDA | Công khai | `GET /events/<eid>/report` | `public/report.html` | Đã hoàn thiện (KDA tổng từ dữ liệu gốc) |
| UI08 | Đăng nhập | Khách | `GET/POST /login` | `account/login.html` | Đã hoàn thiện (khóa sai 8 lần/5 phút) |
| UI09 | Hồ sơ sinh viên | Sinh viên | `GET/POST /profile` | `account/profile.html` | Đã hoàn thiện (khóa đổi Ingame ID khi giữ chỗ) |
| UI10 | Danh sách đội tuyển | Công khai / SV | `GET /teams` | `public/teams.html` | **Đã bổ sung mới** (ẩn MSSV, tìm không dấu) |
| UI11 | Tạo đội tuyển | SV chưa có đội | `GET /my-team`, `POST /teams` | `team/my_team.html` | Đã hoàn thiện (avatar sinh từ tên viết tắt) |
| UI12 | Quản lý thành viên | Đội trưởng / TV | `GET /my-team`, `POST /teams/<tid>/invite`, `/member` | `team/my_team.html` | Đã hoàn thiện |
| UI13 | Xử lý lời mời | SV được mời | `GET /my-team`, `POST /invites/<mid>` | `team/my_team.html` | Đã hoàn thiện |
| UI14 | Đăng ký tham gia giải | Đội trưởng | `GET/POST /events/<eid>/register` | `team/entry_form.html` | Đã hoàn thiện (chọn 3 trạng thái, 5 chính + 0–2 dự bị) |
| UI15 | Theo dõi đăng ký | Đội trưởng / TV | `GET /my-team`, `POST /entries/<id>/withdraw` | `team/my_team.html` | Đã hoàn thiện |
| UI16 | Dashboard quản lý | Ban tổ chức | `GET /` | `public/home.html` | Đã hoàn thiện (khối Việc cần xử lý) |
| UI17 | Quản lý giải đấu | Ban tổ chức | `GET/POST /events/new`, `/events/<eid>/edit`, `/state` | `manage/event_form.html`, `manage/event_edit.html`, `public/event.html` | Đã hoàn thiện |
| UI18 | Duyệt hồ sơ | Ban tổ chức | `GET /events/<eid>#teams`, `POST /entries/<id>/review` | `public/event.html` | Đã hoàn thiện (mở sẵn đội hình chờ duyệt) |
| UI19 | Quản lý lịch thi đấu | Ban tổ chức | `POST /events/<eid>/schedule`, `/matches/<mid>/schedule` | `public/event.html`, `public/match.html` | Đã hoàn thiện |
| UI20 | Quản lý nhánh đấu | Ban tổ chức | `GET /events/<eid>#bracket` | `public/event.html` | Đã hoàn thiện (tự đẩy đội thắng lên nhánh kế) |
| UI21 | Theo dõi kết quả | Ban tổ chức | `GET /matches/<mid>` | `public/match.html` | Đã hoàn thiện |
| UI22 | Xếp hạng & thưởng | Ban tổ chức | `POST /events/<eid>/prizes`, `/budget`, `/finalize` | `public/event.html`, `public/report.html` | Đã hoàn thiện |
| UI23 | Trận được phân công | Trọng tài / BTC | `GET /my-matches` | `manage/my_matches.html` | **Đã bổ sung mới** (gom Đang diễn ra / Sắp tới / Đã xong) |
| UI24 | Chi tiết trận đấu | Công khai / TT | `GET /matches/<mid>`, `POST /matches/<mid>/start` | `public/match.html` | Đã hoàn thiện |
| UI25 | Nhập kết quả ván | Trọng tài / BTC | `POST /matches/<mid>/games` | `public/match.html` | Đã hoàn thiện (kiểm tra `version`) |
| UI26 | Nhập chỉ số KDA | Trọng tài / BTC | `POST /matches/<mid>/games` | `public/match.html` | Đã hoàn thiện (tách 2 khối theo đội) |
| UI27 | Xác nhận dữ liệu | Trọng tài / BTC | `POST /matches/<mid>/games` | `public/match.html` | Đã hoàn thiện (kiểm tra 5/5 trên UI & giao dịch máy chủ) |
| UI28 | Cảnh báo sai lệch K/D | BTC / Trọng tài | `GET/POST /matches/<mid>` | `public/match.html`, `error.html` | Đã hoàn thiện (đối soát tổng K/D trực tiếp; chỉ BTC lưu ngoại lệ) |
| UI29 | Quản lý tài khoản | Quản trị viên | `GET /admin`, `POST /admin/users/<uid>` | `admin/admin.html` | Đã hoàn thiện (tìm kiếm + sửa tại dòng) |
| UI30 | Phân quyền | Quản trị viên | `GET /admin#permissions` | `admin/admin.html` | **Đã bổ sung mới** (ma trận chỉ đọc từ `role_permissions`) |
| UI31 | Theo dõi nhật ký | Admin / BTC | `GET /audit` | `admin/audit.html` | Đã hoàn thiện (phân trang 50 dòng + lọc theo hành động) |
| UI32 | Quản lý thông báo | Đã đăng nhập | `GET/POST /notifications` | `account/notifications.html` | Đã hoàn thiện |
| UI33 | Đăng ký tài khoản | Khách SV | `GET/POST /register` | `account/register.html` | Đã hoàn thiện |
| UI34 | Đổi mật khẩu | Đã đăng nhập | `GET/POST /password` | `account/password.html` | Đã hoàn thiện (đổi xong tự đăng xuất phiên) |

## 2. Đối chiếu cơ sở dữ liệu (SQL Server ↔ SQLite — Bảng 12)

Giữ nguyên 20 bảng trong `app/schema.sql` theo ánh xạ của Bảng 12 trong báo cáo:
- `KHOA`, `LOP`, `SINH_VIEN` → `colleges`, `classes`, `students` (dùng khóa tự tăng `id`, MSSV lưu tại `code UNIQUE`, `game_id UNIQUE`).
- `DOI_TUYEN`, `THANH_VIEN_DOI` → `teams`, `memberships` (có chỉ mục duy nhất `one_current_team`).
- `GIAI_DAU`, `THAM_SO_GIAI` → gộp thành `events` (`reserve_max`, `win_points`, `loss_points`, `pool`).
- `DANG_KY`, `DOI_HINH_GIAI` → `entries`, `rosters` (có chỉ mục duy nhất `no_cross_team` theo cờ `holding=1`).
- `VONG_DAU`, `TRAN_DAU`, `TUONG`, `VAN_DAU`, `CHI_SO_VAN` → `rounds`, `matches`, `heroes`, `games`, `stats`.
- `MUC_THUONG`, `KET_QUA_GIAI` → `prizes`, `final_results`.
- `TAI_KHOAN`, `VAI_TRO`, `CHUC_NANG`, `PHAN_QUYEN` → `users`, `role_permissions`.
- `NHAT_KY`, `THONG_BAO` → `audit`, `notifications`, bổ sung `login_limits` (chống thử đăng nhập sai quá 8 lần/5 phút).

## 3. Các điểm khác biệt còn lại (ngoài phạm vi / tinh gọn)

1. **Tinh gọn giao diện xoay quanh 4 chức năng chính:** Lược bỏ 2 trang phụ `/notifications` (UI32) và `/audit` (UI31) cùng tab ma trận phân quyền tĩnh trên UI (UI30) để giao diện tập trung vào 4 luồng nghiệp vụ cốt lõi (Hồ sơ & Đội → Giải & Đăng ký → Lịch/Nhánh & Nhập KDA → Tra cứu, Xếp hạng & Thưởng). Bảng `audit` vẫn tự động ghi vết các thao tác nghiệp vụ trong SQL Server.
2. **Logo đội tuyển (UI11):** Báo cáo ghi "dự kiến"; không làm chức năng tải ảnh lên máy chủ, thay bằng avatar chữ viết tắt kết hợp 8 lớp màu cố định không dùng `style` inline.
3. **Cơ sở dữ liệu SQL Server:** Chạy trực tiếp trên **SQL Server (`localhost`, CSDL `ARENA`)** với 20 bảng theo `app/schema_mssql.sql`.
