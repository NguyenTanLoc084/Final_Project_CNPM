"""Nạp bộ dữ liệu lớn (30 đội tuyển, ~100+ trận đấu, ~240+ ván, đa dạng tướng & K/D/A hợp lý)
trực tiếp vào cơ sở dữ liệu hiện tại (mặc định SQL Server ARENA).

Chạy: python -m app.seed_large
"""

from datetime import datetime, timedelta, timezone
import random
from werkzeug.security import generate_password_hash
from . import create_app
from .db import get_db, transaction, now, audit
from .events import create_schedule
from .matches import save_game
from .reports import finalize
from .seed import seed_demo

HCMUE_COLLEGES = [
    # Khoa học tự nhiên & Công nghệ
    ("Công nghệ thông tin", ["CNTT K50", "CNTT K49"]),
    ("Toán - Tin học", ["Sư phạm Tin K50", "Sư phạm Toán K50"]),
    ("Vật lý", ["Vật lý K50"]),
    ("Hóa học", ["Hóa học K50"]),
    ("Sinh học", ["Sinh học K50"]),
    # Khoa học xã hội & Nhân văn
    ("Ngữ Văn", ["Ngữ Văn K50"]),
    ("Lịch sử", ["Lịch sử K50"]),
    ("Địa lý", ["Địa lý K50"]),
    ("Giáo dục chính trị", ["GD Chính trị K50"]),
    # Ngoại ngữ
    ("Tiếng Anh", ["Tiếng Anh K50"]),
    ("Tiếng Pháp", ["Tiếng Pháp K50"]),
    ("Tiếng Nga", ["Tiếng Nga K50"]),
    ("Tiếng Trung", ["Tiếng Trung K50"]),
    ("Tiếng Nhật", ["Tiếng Nhật K50"]),
    ("Tiếng Hàn Quốc", ["Tiếng Hàn K50"]),
    # Khoa học giáo dục & Đặc thù
    ("Tâm lý học", ["Tâm lý học K50"]),
    ("Khoa học Giáo dục", ["KH Giáo dục K50"]),
    ("Giáo dục Tiểu học", ["GD Tiểu học K50"]),
    ("Giáo dục Mầm non", ["GD Mầm non K50"]),
    ("Giáo dục Đặc biệt", ["GD Đặc biệt K50"]),
    ("Giáo dục Thể chất", ["GD Thể chất K50"]),
    ("Giáo dục Quốc phòng", ["GD Quốc phòng K50"]),
]

EXTRA_TEAMS = [
    ("CNTT Cyber Dragons", "CIT"),
    ("Toán - Tin Storm", "MTH"),
    ("Vật Lý Spark", "PHY"),
    ("Hóa Học Blaze", "CHM"),
    ("Sinh Học Venom", "BIO"),
    ("Ngữ Văn Ink Blades", "LIT"),
    ("Lịch Sử Iron Guard", "HIS"),
    ("Địa Lý Atlas Five", "GEO"),
    ("GD Chính Trị Shield", "POL"),
    ("Tiếng Anh Royals", "ENG"),
    ("Tiếng Pháp Lumière", "FRA"),
    ("Tiếng Nga Frostbite", "RUS"),
    ("Tiếng Trung Dragons", "CHN"),
    ("Tiếng Nhật Sakura", "JPN"),
    ("Tiếng Hàn Seoul Five", "KOR"),
    ("Tâm Lý Mind Breakers", "PSY"),
    ("KH Giáo Dục Nova", "EDU"),
    ("GD Tiểu Học Starlight", "PRI"),
    ("GD Mầm Non Sunny", "PRE"),
    ("GD Đặc Biệt Hearts", "SPE"),
    ("GD Thể Chất Lions", "PED"),
    ("GD Quốc Phòng Rangers", "DEF"),
    ("CNTT K49 Quantum", "IT4"),
    ("Toán - Tin K49 Vector", "MT4"),
    ("Tiếng Anh K49 Eagles", "EN4"),
    ("HCMUE Rising Stars", "HRS"),
]

HO = [
    "Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Hoàng", "Phan", "Vũ",
    "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý",
]
TEN_DEM = [
    "Minh", "Hoàng", "Gia", "Quốc", "Anh", "Đức", "Thanh", "Hữu",
    "Tuấn", "Nhật", "Ngọc", "Khánh", "Bảo", "Trọng", "Xuân", "Thảo",
]
TEN = [
    "Khang", "Huy", "Nam", "Kiệt", "Đạt", "Phúc", "Long", "Khoa",
    "Phong", "Quân", "Thịnh", "Tùng", "Vinh", "Triết", "Hưng", "Linh",
    "Trang", "Vy", "Nhi", "Hân", "Tâm", "Sơn", "Hải", "Duy",
]
IGN_SUFFIX = ["Pro", "99", "VN", "Zz", "Mid", "AD", "Jgl", "Top", "SP", "GG", "04", "05", "X", "TV"]


def _generate_realistic_game(rng, team_a, team_b, roster_a, roster_b, winner_id, all_hero_ids, meta_hero_ids):
    """Sinh 10 dòng chỉ số (5v5) thực tế theo từng vị trí, bảo đảm tuyệt đối ΣKills A = ΣDeaths B."""
    duration = rng.randint(680, 1560)  # 11p20s -> 26p00s
    dur_min = duration / 60.0

    # Đội thắng thường có tổng Kills nhỉnh hơn (12..28), đội thua (6..22)
    win_kills = rng.randint(14, 28)
    lose_kills = max(5, min(win_kills + rng.randint(-10, 4), 24))
    kills_a, kills_b = (win_kills, lose_kills) if winner_id == team_a else (lose_kills, win_kills)

    # Phân bổ 10 tướng khác nhau (ưu tiên 70% nhóm meta + 30% đa dạng trong 130 tướng)
    chosen_pool = set()
    bans = []
    # 3-4 lượt cấm mỗi đội từ nhóm meta + ngẫu nhiên
    ban_pool = list(meta_hero_ids)
    rng.shuffle(ban_pool)
    for tid in (team_a, team_b):
        for _ in range(rng.choice([3, 4])):
            cand = ban_pool.pop() if ban_pool and rng.random() < 0.78 else rng.choice(all_hero_ids)
            while cand in chosen_pool:
                cand = rng.choice(all_hero_ids)
            chosen_pool.add(cand)
            bans.append((tid, cand))

    picks = []
    for _ in range(10):
        cand = rng.choice(meta_hero_ids) if rng.random() < 0.65 else rng.choice(all_hero_ids)
        while cand in chosen_pool:
            cand = rng.choice(all_hero_ids)
        chosen_pool.add(cand)
        picks.append(cand)

    def _split_total(total, weights):
        """Chia tổng số nguyên theo trọng số vai trò (Rừng/AD cao, Trợ thủ thấp)."""
        raw = [w * rng.uniform(0.65, 1.35) for w in weights]
        s = sum(raw) or 1.0
        parts = [int(total * x / s) for x in raw]
        rem = total - sum(parts)
        for _ in range(rem):
            idx = rng.choices(range(5), weights=raw, k=1)[0]
            parts[idx] += 1
        return parts

    # 5 vị trí: [Rừng, Xạ thủ, Pháp sư, Đường Tà Thần, Trợ thủ]
    k_weights = [3.0, 2.8, 2.0, 1.5, 0.5]
    d_weights = [1.5, 1.8, 1.6, 2.1, 2.6]

    ka_list = _split_total(kills_a, k_weights)
    kb_list = _split_total(kills_b, k_weights)
    # Bảo toàn QD04: ΣDeaths đội B = ΣKills đội A và ΣDeaths đội A = ΣKills đội B
    da_list = _split_total(kills_b, d_weights)
    db_list = _split_total(kills_a, d_weights)

    rows = []
    for side_idx, (tid, sids, k_list, d_list, team_total_k) in enumerate([
        (team_a, roster_a[:5], ka_list, da_list, kills_a),
        (team_b, roster_b[:5], kb_list, db_list, kills_b),
    ]):
        is_win = tid == winner_id
        for pos in range(5):
            k = k_list[pos]
            d = d_list[pos]
            # Assists phụ thuộc tổng kills của đồng đội (Trợ thủ & Pháp sư cao nhất)
            other_k = max(0, team_total_k - k)
            a_ratio = [0.42, 0.38, 0.56, 0.45, 0.78][pos] * rng.uniform(0.75, 1.2)
            a = min(other_k, max(0, int(round(other_k * a_ratio))))
            # Vàng thực tế theo vị trí & thời lượng ván (~520..920 vàng/phút)
            base_gpm = [790, 820, 700, 670, 510][pos]
            gpm = base_gpm * (1.08 if is_win else 0.92) * rng.uniform(0.9, 1.12)
            gold = int(round(gpm * dur_min + k * 140 + a * 45))
            rows.append(
                dict(
                    student_id=sids[pos],
                    team_id=tid,
                    hero_id=picks[side_idx * 5 + pos],
                    kills=k,
                    deaths=d,
                    assists=a,
                    gold=gold,
                )
            )
    return duration, rows, bans


def seed_large_dataset():
    rng = random.Random(2026)
    app = create_app()
    with app.app_context():
        seed_demo()
        with transaction() as db:
            existing_teams = db.execute("SELECT COUNT(*) n FROM teams").fetchone()["n"]
            if existing_teams >= 28:
                print(f"CSDL da co {existing_teams} doi tuyen; giu nguyen khong nap trung.")
                return

            # 1. Thêm đủ 22 Khoa & Bộ môn HCMUE kèm lớp sinh hoạt
            class_ids = [r["id"] for r in db.execute("SELECT id FROM classes").fetchall()]
            for cname, cl_list in HCMUE_COLLEGES:
                row = db.execute("SELECT id FROM colleges WHERE name=?", (cname,)).fetchone()
                cid = row["id"] if row else db.execute("INSERT INTO colleges(name) VALUES(?)", (cname,)).lastrowid
                for cl in cl_list:
                    crow = db.execute("SELECT id FROM classes WHERE name=?", (cl,)).fetchone()
                    if not crow:
                        class_ids.append(
                            db.execute("INSERT INTO classes(college_id,name) VALUES(?,?)", (cid, cl)).lastrowid
                        )

            # 2. Tạo thêm 26 đội tuyển (tổng 30 đội), mỗi đội 6 thành viên
            pw_hash = generate_password_hash("Arena@2026")
            stu_num = db.execute("SELECT COUNT(*) n FROM students").fetchone()["n"]
            cap_idx = existing_teams

            for tname, tag in EXTRA_TEAMS:
                if db.execute("SELECT 1 FROM teams WHERE name=?", (tname,)).fetchone():
                    continue
                cap_idx += 1
                members = []
                for j in range(6):
                    stu_num += 1
                    full_name = f"{rng.choice(HO)} {rng.choice(TEN_DEM)} {rng.choice(TEN)}"
                    ign = f"{tag}_{rng.choice(TEN)}{rng.choice(IGN_SUFFIX)}{stu_num % 10}"
                    sid = db.execute(
                        "INSERT INTO students(code,full_name,game_id,ign,class_id) VALUES(?,?,?,?,?)",
                        (f"DEMO{stu_num:03}", full_name, f"GAME{stu_num:03}", ign, rng.choice(class_ids)),
                    ).lastrowid
                    members.append(sid)
                    uname = f"doitruong{cap_idx}" if j == 0 else f"sv{stu_num:03}"
                    db.execute(
                        "INSERT INTO users(username,password_hash,student_id,role) VALUES(?,?,?,'student')",
                        (uname, pw_hash, sid),
                    )
                tid = db.execute(
                    "INSERT INTO teams(name,tag,captain_id) VALUES(?,?,?)",
                    (tname, tag, members[0]),
                ).lastrowid
                for sid in members:
                    db.execute(
                        "INSERT INTO memberships(team_id,student_id,status) VALUES(?,?,'accepted')",
                        (tid, sid),
                    )

            all_teams = [r["id"] for r in db.execute("SELECT id FROM teams ORDER BY id").fetchall()]
            all_hero_ids = [r["id"] for r in db.execute("SELECT id FROM heroes WHERE active=1 ORDER BY id").fetchall()]
            meta_hero_ids = rng.sample(all_hero_ids, min(42, len(all_hero_ids)))
            # Sức mạnh ẩn của mỗi đội để tỉ lệ thắng có tính nhất quán (tốt cho mô hình ML!)
            team_power = {tid: rng.uniform(0.25, 0.95) for tid in all_teams}

            organizer = db.execute("SELECT * FROM users WHERE username='btc'").fetchone()
            referee = db.execute("SELECT * FROM users WHERE username='trongtai'").fetchone()
            n = datetime.now(timezone.utc)
            fmt = lambda d: d.strftime("%Y-%m-%dT%H:%M")

            def _enroll(eid, team_ids):
                for tid in team_ids:
                    entry = db.execute(
                        "INSERT INTO entries(event_id,team_id,status,reviewer_id,created) VALUES(?,?,'approved',?,?)",
                        (eid, tid, organizer["id"], now()),
                    ).lastrowid
                    mems = [
                        r["student_id"]
                        for r in db.execute(
                            "SELECT student_id FROM memberships WHERE team_id=? AND status='accepted' ORDER BY student_id",
                            (tid,),
                        ).fetchall()
                    ]
                    for idx, sid in enumerate(mems[:7]):
                        db.execute(
                            "INSERT INTO rosters(entry_id,event_id,student_id,starter,holding) VALUES(?,?,?,?,1)",
                            (entry, eid, sid, int(idx < 5)),
                        )

            def _play_match(m_id):
                m = db.execute("SELECT * FROM matches WHERE id=?", (m_id,)).fetchone()
                if m["state"] == "bye" or not m["team_a"] or not m["team_b"]:
                    return
                db.execute("UPDATE matches SET state='live' WHERE id=?", (m_id,))
                roster_a = [
                    r["student_id"]
                    for r in db.execute(
                        "SELECT r.student_id FROM rosters r JOIN entries e ON e.id=r.entry_id WHERE e.event_id=? AND e.team_id=? ORDER BY r.starter DESC, r.student_id",
                        (m["event_id"], m["team_a"]),
                    ).fetchall()
                ]
                roster_b = [
                    r["student_id"]
                    for r in db.execute(
                        "SELECT r.student_id FROM rosters r JOIN entries e ON e.id=r.entry_id WHERE e.event_id=? AND e.team_id=? ORDER BY r.starter DESC, r.student_id",
                        (m["event_id"], m["team_b"]),
                    ).fetchall()
                ]
                pa = team_power.get(m["team_a"], 0.5)
                pb = team_power.get(m["team_b"], 0.5)
                prob_a = pa / (pa + pb)
                need = m["best_of"] // 2 + 1
                sa = sb = 0
                game_no = 0
                while sa < need and sb < need:
                    game_no += 1
                    fresh = db.execute("SELECT * FROM matches WHERE id=?", (m_id,)).fetchone()
                    winner_id = m["team_a"] if rng.random() < prob_a else m["team_b"]
                    if winner_id == m["team_a"]:
                        sa += 1
                    else:
                        sb += 1
                    dur, rows, bans = _generate_realistic_game(
                        rng, m["team_a"], m["team_b"], roster_a, roster_b, winner_id, all_hero_ids, meta_hero_ids
                    )
                    save_game(
                        db,
                        organizer,
                        fresh["id"],
                        fresh["version"],
                        game_no,
                        winner_id,
                        dur,
                        rows,
                        bans=bans,
                    )

            # 3. Giải lớn A: Vòng tròn 12 đội (66 trận Bo3, đã hoàn tất & chốt thưởng)
            ev_rr = db.execute(
                "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'roundrobin','locked',?,?,20000000)",
                ("Giải Liên Quân Các Khoa HCMUE · Mùa Xuân", fmt(n - timedelta(days=90)), fmt(n - timedelta(days=75))),
            ).lastrowid
            _enroll(ev_rr, all_teams[:12])
            for rk, amt in [(1, 8000000), (2, 5000000), (3, 3000000), (4, 1500000)]:
                db.execute("INSERT INTO prizes(event_id,rank,amount) VALUES(?,?,?)", (ev_rr, rk, amt))
            create_schedule(db, organizer, ev_rr, 3, fmt(n - timedelta(days=70)), referee["id"])
            db.execute("UPDATE events SET status='live' WHERE id=?", (ev_rr,))
            for r in db.execute("SELECT id FROM matches WHERE event_id=? ORDER BY id", (ev_rr,)).fetchall():
                _play_match(r["id"])
            finalize(db, organizer, ev_rr, "Xếp hạng vòng tròn theo điểm, hiệu số ván và điều lệ đồng hạng.")

            # 4. Giải lớn B: Loại trực tiếp 16 đội (15 trận Bo5, đã hoàn tất & chốt thưởng)
            ev_ko = db.execute(
                "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','locked',?,?,30000000)",
                ("Siêu Cúp Khoa - Bộ Môn HCMUE 2026", fmt(n - timedelta(days=60)), fmt(n - timedelta(days=48))),
            ).lastrowid
            _enroll(ev_ko, all_teams[12:28])
            for rk, amt in [(1, 14000000), (2, 8000000), (3, 3000000)]:
                db.execute("INSERT INTO prizes(event_id,rank,amount) VALUES(?,?,?)", (ev_ko, rk, amt))
            create_schedule(db, organizer, ev_ko, 5, fmt(n - timedelta(days=45)), referee["id"])
            db.execute("UPDATE events SET status='live' WHERE id=?", (ev_ko,))
            for r in db.execute("SELECT id FROM matches WHERE event_id=? ORDER BY id", (ev_ko,)).fetchall():
                _play_match(r["id"])
            finalize(db, organizer, ev_ko, "Hai đội thua bán kết đồng hạng 3 theo điều lệ loại trực tiếp.")

            # 5. Giải lớn C: Loại trực tiếp 24 đội (23 trận + BYE, đang thi đấu ở vòng Tứ kết)
            ev_live = db.execute(
                "INSERT INTO events(name,format,status,opens,closes,pool) VALUES(?,'knockout','locked',?,?,25000000)",
                ("HCMUE Arena Championship · Mùa Hè 2026", fmt(n - timedelta(days=30)), fmt(n - timedelta(days=18))),
            ).lastrowid
            _enroll(ev_live, all_teams[:24])
            for rk, amt in [(1, 12000000), (2, 7000000), (3, 3000000)]:
                db.execute("INSERT INTO prizes(event_id,rank,amount) VALUES(?,?,?)", (ev_live, rk, amt))
            create_schedule(db, organizer, ev_live, 3, fmt(n - timedelta(days=14)), referee["id"])
            db.execute("UPDATE events SET status='live' WHERE id=?", (ev_live,))
            live_matches = db.execute("SELECT id FROM matches WHERE event_id=? ORDER BY id", (ev_live,)).fetchall()
            # Đánh xong 18 trận đầu, chừa các trận Bán kết / Chung kết để giải đang live
            for r in live_matches[:18]:
                _play_match(r["id"])

            audit(db, organizer, "seed.large", "demo", "Nạp bộ dữ liệu lớn 30 đội và hơn 100 trận đấu")

        db = get_db()
        summary = {
            t: db.execute(f"SELECT COUNT(*) n FROM {t}").fetchone()["n"]
            for t in ["teams", "students", "events", "matches", "games", "stats", "bans"]
        }
        print("DA NAP BO DU LIEU LON THANH CONG:", summary)


if __name__ == "__main__":
    seed_large_dataset()
