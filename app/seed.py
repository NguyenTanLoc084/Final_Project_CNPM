"""Dữ liệu mẫu phục vụ chạy thử (không ghi đè dữ liệu đã có)."""

from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash
from .db import transaction, now, audit
from .events import create_schedule
from .matches import save_game
from .reports import finalize

PERMISSIONS = {
    "admin": ["admin", "audit"],
    "organizer": ["event", "result", "audit"],
    "referee": ["result"],
    "student": ["team"],
}

HEROES = [
    # 30 tướng quen thuộc đầu tiên (giữ nguyên thứ tự ID 1..30)
    "Valhein", "Krixi", "Butterfly", "Thane", "Maloch",
    "Violet", "Nakroth", "Alice", "Lauriel", "Yorn",
    "Murad", "Tulen", "Florentino", "Elsu", "Hayate",
    "Aoi", "Keera", "Kaine", "Paine", "Zuka",
    "Aya", "Helen", "Gildur", "Grakk", "Lumburr",
    "Liliana", "Raz", "Richter", "Omen", "Stuart",
    # 100 tướng Liên Quân Mobile bổ sung (tổng đúng 130 tướng)
    "Airi", "Aleister", "Allain", "Amily", "Annette",
    "Arduin", "Arthur", "Arum", "Astrid", "Ata",
    "Azzen'Ka", "Baldum", "Bijan", "Billow", "Biron",
    "Bolt Baron", "Bonnie", "Bright", "Capheny", "Celica",
    "Charlotte", "Chaugnar", "Chicha", "Cresht", "D'Arcy",
    "Dextra", "Dirak", "Dolia", "Dyadia", "Eland'orr",
    "Enzo", "Erin", "Errol", "Fennik", "Goverra",
    "Heino", "Iggy", "Ignis", "Ilumia", "Ishar",
    "Jinna", "Joker", "Kahlii", "Kil'Groth", "Kriknak",
    "Krizzix", "Laville", "Lindis", "Lorion", "Lu Bu",
    "Marja", "Max", "Mganga", "Mina", "Ming",
    "Moren", "Natalya", "Omega", "Ormarr", "Preyta",
    "Qi", "Quillen", "Rouie", "Rourke", "Roxie",
    "Ryoma", "Sephera", "Sinestrea", "Skud", "Slimz",
    "Superman", "Taara", "Tachi", "TeeMee", "Tel'Annas",
    "The Flash", "Thorne", "Toro", "Veera", "Veres",
    "Volkath", "Wiro", "Wisp", "Wonder Woman", "Wukong",
    "Xeniel", "Yan", "Yena", "Yue", "Zanis",
    "Zata", "Zephys", "Zill", "Zip", "Feyd",
    "Augran", "Sima Yi", "Yao", "Milady", "Meng Ya",
]

STUDENTS_DEMO = [
    # Đội 1: HCMUE Phoenix (PHX)
    ("Nguyễn Minh Khôi", "Kaito"),
    ("Trần Hoàng Nam", "NamLuu"),
    ("Lê Quốc Bảo", "BaoQuoc"),
    ("Phạm Gia Huy", "HuyG"),
    ("Võ Thành Đạt", "DatVo99"),
    ("Đỗ Anh Tuấn", "TuanMid"),
    ("Bùi Nhật Minh", "MinhSupp"),
    # Đội 2: Saigon Titans (TTN)
    ("Huỳnh Tuấn Kiệt", "KietSG"),
    ("Ngô Đức Thịnh", "ThinhAD"),
    ("Dương Hải Đăng", "DangRung"),
    ("Lý Trọng Nghĩa", "NghiaTop"),
    ("Trịnh Công Danh", "DanhPro"),
    ("Vũ Hoàng Long", "LongTitan"),
    ("Phan Thế Anh", "AnhSP"),
    # Đội 3: Cyber Wolves (WLF)
    ("Đặng Hữu Phước", "PhuocWLF"),
    ("Cao Minh Triết", "TrietKZ"),
    ("Hồ Thanh Phong", "Phong99"),
    ("Mai Xuân Trường", "TruongJgl"),
    ("Tạ Quang Vinh", "VinhLane"),
    ("Lâm Chí Khang", "KhangSub"),
    ("Châu Gia Khánh", "KhanhMV"),
    # Đội 4: Lotus Gaming (LTS)
    ("Nguyễn Thảo Vy", "VyLotus"),
    ("Trần Ngọc Hân", "HanMid"),
    ("Lê Hoàng Phúc", "PhucLTS"),
    ("Phạm Duy Khánh", "KhanhDK"),
    ("Võ Nhật Hào", "HaoSP"),
    ("Đinh Quốc Hưng", "HungAD"),
    ("Tô Minh Quân", "QuanTop"),
]


def seed_demo():
    with transaction() as db:
        if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return False

        for role, perms in PERMISSIONS.items():
            for p in perms:
                db.execute(
                    "INSERT OR IGNORE INTO role_permissions VALUES(?,?)", (role, p)
                )

        college_ids = {}
        for idx, cname in enumerate(
            ["Công nghệ thông tin", "Toán - Tin học", "Vật lý"], 1
        ):
            college_ids[idx] = db.execute(
                "INSERT INTO colleges(name) VALUES(?)", (cname,)
            ).lastrowid

        class_ids = []
        for cid_idx, clname in [
            (1, "CNTT K50"),
            (1, "CNTT K49"),
            (2, "Sư phạm Tin K50"),
            (3, "Vật lý K50"),
        ]:
            class_ids.append(
                db.execute(
                    "INSERT INTO classes(college_id,name) VALUES(?,?)",
                    (college_ids[cid_idx], clname),
                ).lastrowid
            )

        pw_hash = generate_password_hash("Arena@2026")
        for username, role in [
            ("admin", "admin"),
            ("btc", "organizer"),
            ("trongtai", "referee"),
        ]:
            db.execute(
                "INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                (username, pw_hash, role),
            )

        for hero in HEROES:
            db.execute("INSERT INTO heroes(name) VALUES(?)", (hero,))

        team_specs = [
            ("HCMUE Phoenix", "PHX"),
            ("Saigon Titans", "TTN"),
            ("Cyber Wolves", "WLF"),
            ("Lotus Gaming", "LTS"),
        ]
        for index, (name, tag) in enumerate(team_specs):
            members = []
            for j in range(7):
                number = index * 7 + j + 1
                full_name, ign = STUDENTS_DEMO[number - 1]
                class_id = class_ids[(number - 1) % len(class_ids)]
                sid = db.execute(
                    "INSERT INTO students(code,full_name,game_id,ign,class_id) VALUES(?,?,?,?,?)",
                    (f"DEMO{number:03}", full_name, f"GAME{number:03}", ign, class_id),
                ).lastrowid
                members.append(sid)
                username = f"doitruong{index + 1}" if j == 0 else f"sv{number:02}"
                db.execute(
                    "INSERT INTO users(username,password_hash,student_id,role) VALUES(?,?,?,'student')",
                    (username, pw_hash, sid),
                )
            tid = db.execute(
                "INSERT INTO teams(name,tag,captain_id) VALUES(?,?,?)",
                (name, tag, members[0]),
            ).lastrowid
            for sid in members:
                db.execute(
                    "INSERT INTO memberships(team_id,student_id,status) VALUES(?,?,'accepted')",
                    (tid, sid),
                )

        n = datetime.now(timezone.utc)
        fmt = lambda d: d.strftime("%Y-%m-%dT%H:%M")

        # Các giải đấu mẫu ở đủ trạng thái
        e1 = db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','locked',?,?,5000000)",
            ("HCMUE Campus Cup", fmt(n - timedelta(days=10)), fmt(n - timedelta(days=1))),
        ).lastrowid

        # Giải vòng tròn đang thi đấu
        e2 = db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'roundrobin','locked',?,?,3000000)",
            ("Student League · Mùa thu", fmt(n - timedelta(days=10)), fmt(n - timedelta(days=1))),
        ).lastrowid

        # Giải đang mở đăng ký
        db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','open',?,?,2000000)",
            ("Freshman Open · Chào tân sinh viên", fmt(n - timedelta(days=1)), fmt(n + timedelta(days=30))),
        )

        # Giải loại trực tiếp đã kết thúc
        e4 = db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','locked',?,?,6000000)",
            ("Giải Mùa Xuân HCMUE 2026", fmt(n - timedelta(days=40)), fmt(n - timedelta(days=25))),
        ).lastrowid

        # Giải mở đăng ký có sẵn hồ sơ chờ duyệt
        e5 = db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','open',?,?,4000000)",
            ("Cúp Câu lạc bộ Mở rộng", fmt(n - timedelta(days=2)), fmt(n + timedelta(days=20))),
        ).lastrowid

        # Giải bản nháp
        db.execute(
            "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'roundrobin','draft',?,?,2500000)",
            ("Giải Giao hữu Khối Khoa học", fmt(n + timedelta(days=10)), fmt(n + timedelta(days=35))),
        )

        # Nộp và duyệt 4 đội cho giải 1, 2, 4
        for eid in [e1, e2, e4]:
            for team in db.execute("SELECT * FROM teams ORDER BY id").fetchall():
                entry = db.execute(
                    "INSERT INTO entries(event_id,team_id,status,reviewer_id,created) VALUES(?,?,'approved',2,?)",
                    (eid, team["id"], now()),
                ).lastrowid
                for i, member in enumerate(
                    db.execute(
                        "SELECT student_id FROM memberships WHERE team_id=? ORDER BY student_id",
                        (team["id"],),
                    ).fetchall()
                ):
                    db.execute(
                        "INSERT INTO rosters(entry_id,event_id,student_id,starter,holding) VALUES(?,?,?,?,1)",
                        (entry, eid, member[0], int(i < 5)),
                    )
            prizes_map = (
                [(1, 3000000), (2, 2000000)]
                if eid == e1
                else [(1, 2000000), (2, 1000000)]
                if eid == e2
                else [(1, 3000000), (2, 2000000), (3, 500000)]
            )
            for rank, amount in prizes_map:
                db.execute("INSERT INTO prizes VALUES(?,?,?)", (eid, rank, amount))

        # 2 hồ sơ chờ duyệt cho giải 5 (để bảng việc BTC có dữ liệu thật)
        for tid in (2, 3):
            entry = db.execute(
                "INSERT INTO entries(event_id,team_id,status,created) VALUES(?,?,'pending',?)",
                (e5, tid, now()),
            ).lastrowid
            for i, member in enumerate(
                db.execute(
                    "SELECT student_id FROM memberships WHERE team_id=? ORDER BY student_id",
                    (tid,),
                ).fetchall()
            ):
                db.execute(
                    "INSERT INTO rosters(entry_id,event_id,student_id,starter,holding) VALUES(?,?,?,?,1)",
                    (entry, e5, member[0], int(i < 5)),
                )

        organizer = db.execute("SELECT * FROM users WHERE username='btc'").fetchone()

        # Lịch & ván 1 cho giải 2 (đang thi đấu)
        create_schedule(db, organizer, e2, 3, fmt(n + timedelta(days=1)), 3)
        db.execute("UPDATE events SET status='live' WHERE id=?", (e2,))
        m = db.execute(
            "SELECT * FROM matches WHERE event_id=? ORDER BY id LIMIT 1", (e2,)
        ).fetchone()
        db.execute("UPDATE matches SET state='live' WHERE id=?", (m["id"],))
        rows = []
        hero_idx = 0
        for tid in [m["team_a"], m["team_b"]]:
            for sid in db.execute(
                "SELECT r.student_id FROM rosters r JOIN entries e ON e.id=r.entry_id WHERE e.event_id=? AND e.team_id=? AND r.starter=1",
                (e2, tid),
            ).fetchall():
                hero_idx += 1
                rows.append(
                    dict(
                        student_id=sid[0],
                        team_id=tid,
                        hero_id=hero_idx,
                        kills=3 if tid == m["team_a"] else 1,
                        deaths=1 if tid == m["team_a"] else 3,
                        assists=4 if tid == m["team_a"] else 2,
                        gold=9400 if tid == m["team_a"] else 7600,
                    )
                )
        save_game(
            db,
            organizer,
            m["id"],
            1,
            1,
            m["team_a"],
            1140,
            rows,
            bans=[
                (m["team_a"], 13), (m["team_a"], 16), (m["team_a"], 21),
                (m["team_b"], 14), (m["team_b"], 26), (m["team_b"], 30),
            ],
        )

        # Chạy xong các trận của giải 4 để có dữ liệu xếp hạng và thưởng mẫu
        create_schedule(db, organizer, e4, 3, fmt(n - timedelta(days=20)), 3)
        db.execute("UPDATE events SET status='live' WHERE id=?", (e4,))
        for mid_row in db.execute(
            "SELECT id FROM matches WHERE event_id=? ORDER BY id", (e4,)
        ).fetchall():
            fm = db.execute("SELECT * FROM matches WHERE id=?", (mid_row["id"],)).fetchone()
            if fm["state"] == "bye":
                continue
            db.execute("UPDATE matches SET state='live' WHERE id=?", (fm["id"],))
            for game_no in (1, 2):
                fresh = db.execute("SELECT * FROM matches WHERE id=?", (fm["id"],)).fetchone()
                g_rows = []
                h_i = game_no * 5
                for tid in [fresh["team_a"], fresh["team_b"]]:
                    for sid in db.execute(
                        "SELECT r.student_id FROM rosters r JOIN entries e ON e.id=r.entry_id WHERE e.event_id=? AND e.team_id=? AND r.starter=1",
                        (e4, tid),
                    ).fetchall():
                        h_i = (h_i % 20) + 1
                        g_rows.append(
                            dict(
                                student_id=sid[0],
                                team_id=tid,
                                hero_id=h_i,
                                kills=4 if tid == fresh["team_a"] else 2,
                                deaths=2 if tid == fresh["team_a"] else 4,
                                assists=5 if tid == fresh["team_a"] else 3,
                                gold=10800 if tid == fresh["team_a"] else 8500,
                            )
                        )
                save_game(
                    db,
                    organizer,
                    fresh["id"],
                    fresh["version"],
                    game_no,
                    fresh["team_a"],
                    1080 + game_no * 90,
                    g_rows,
                    bans=[
                        (fresh["team_a"], 13), (fresh["team_a"], 16), (fresh["team_a"], 22),
                        (fresh["team_b"], 14), (fresh["team_b"], 26), (fresh["team_b"], 21),
                    ],
                )
        finalize(db, organizer, e4, "Hai đội thua bán kết đồng hạng 3 theo điều lệ giải.")

        audit(db, organizer, "seed.init", "demo", "Khởi tạo dữ liệu mẫu ARENA")
    return True
