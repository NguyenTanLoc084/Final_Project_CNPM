"""Quản lý trận đấu, bắt đầu trận, nhập kết quả ván, kiểm tra KDA và cập nhật nhánh đấu."""

from flask import (
    Blueprint,
    render_template,
    request,
    g,
    redirect,
    url_for,
    flash,
    abort,
    jsonify,
)
from .db import get_db, query, transaction, audit
from .common import require, permission, integer
from .ml.predictor import predict_match_win, check_stats_anomaly

bp = Blueprint("match", __name__)


def allowed(user, m):
    if not user or user["role"] not in ("organizer", "referee"):
        abort(403)
    if user["role"] == "referee" and m["referee_id"] != user["id"]:
        abort(403)


def roster(mid):
    return query(
        """SELECT s.id,s.ign,s.full_name,s.code,r.starter,e.team_id,t.name team_name FROM matches m
    JOIN entries e ON e.event_id=m.event_id AND e.team_id IN(m.team_a,m.team_b) JOIN rosters r ON r.entry_id=e.id
    JOIN students s ON s.id=r.student_id JOIN teams t ON t.id=e.team_id WHERE m.id=? AND e.status='approved' ORDER BY e.team_id,r.starter DESC,s.id""",
        (mid,),
    )


@bp.get("/my-matches")
def assigned():
    permission("result")
    rows = query(
        """SELECT m.*, r.name round_name, e.name event_name, e.status event_status,
        a.name a_name, a.tag a_tag, b.name b_name, b.tag b_tag,
        (SELECT COUNT(*) FROM games WHERE match_id=m.id AND winner_id=m.team_a) score_a,
        (SELECT COUNT(*) FROM games WHERE match_id=m.id AND winner_id=m.team_b) score_b
        FROM matches m
        JOIN rounds r ON r.id=m.round_id
        JOIN events e ON e.id=m.event_id
        LEFT JOIN teams a ON a.id=m.team_a
        LEFT JOIN teams b ON b.id=m.team_b
        WHERE m.referee_id=?
        ORDER BY CASE m.state WHEN 'live' THEN 0 WHEN 'scheduled' THEN 1 ELSE 2 END, m.starts, m.id""",
        (g.user["id"],),
    )
    groups = {
        "live": [m for m in rows if m["state"] == "live"],
        "scheduled": [m for m in rows if m["state"] == "scheduled"],
        "finished": [m for m in rows if m["state"] in ("finished", "bye")],
    }
    return render_template("manage/my_matches.html", groups=groups, total=len(rows))


@bp.get("/matches/<int:mid>")
def detail(mid):
    m = query(
        """SELECT m.*,a.name a_name,a.tag a_tag,b.name b_name,b.tag b_tag,e.name event_name,e.status event_status,r.name round_name
    FROM matches m JOIN events e ON e.id=m.event_id JOIN rounds r ON r.id=m.round_id LEFT JOIN teams a ON a.id=m.team_a LEFT JOIN teams b ON b.id=m.team_b WHERE m.id=?""",
        (mid,),
        one=True,
    )
    if not m:
        abort(404)
    editable = bool(
        g.user
        and (
            g.user["role"] == "organizer"
            or (g.user["role"] == "referee" and m["referee_id"] == g.user["id"])
        )
    )
    games = query(
        "SELECT g.*,t.name winner_name FROM games g JOIN teams t ON t.id=g.winner_id WHERE g.match_id=? ORDER BY g.number",
        (mid,),
    )
    stats = query(
        "SELECT c.*,s.ign,h.name hero_name FROM stats c JOIN games v ON v.id=c.game_id JOIN students s ON s.id=c.student_id JOIN heroes h ON h.id=c.hero_id WHERE v.match_id=?",
        (mid,),
    )
    game_bans = query(
        "SELECT b.game_id,b.team_id,b.hero_id,h.name hero_name FROM bans b JOIN games v ON v.id=b.game_id JOIN heroes h ON h.id=b.hero_id WHERE v.match_id=?",
        (mid,),
    )
    # Xây dựng dữ liệu bảng tổng kết kiểu Liên Quân Mobile (5v5 + điểm đánh giá + MVP mỗi bên)
    game_boards = {}
    for v in games:
        g_stats = [s for s in stats if s["game_id"] == v["id"]]
        side_a, side_b = [], []
        for s in g_stats:
            won = s["team_id"] == v["winner_id"]
            gold_k = (s["gold"] / 1000.0) if s["gold"] is not None else 8.0
            score = round(
                min(
                    16.0,
                    max(
                        3.5,
                        5.2
                        + s["kills"] * 0.65
                        + s["assists"] * 0.35
                        - s["deaths"] * 0.45
                        + gold_k * 0.14
                        + (1.2 if won else 0.0),
                    ),
                ),
                1,
            )
            entry = dict(
                ign=s["ign"],
                hero_name=s["hero_name"],
                kills=s["kills"],
                deaths=s["deaths"],
                assists=s["assists"],
                gold=s["gold"],
                rating=score,
                is_mvp=False,
            )
            if s["team_id"] == m["team_a"]:
                side_a.append(entry)
            else:
                side_b.append(entry)
        for side in (side_a, side_b):
            if side:
                best = max(side, key=lambda x: (x["rating"], x["kills"], x["assists"]))
                best["is_mvp"] = True
        game_boards[v["id"]] = dict(
            side_a=side_a,
            side_b=side_b,
            kills_a=sum(x["kills"] for x in side_a),
            kills_b=sum(x["kills"] for x in side_b),
            bans_a=[b["hero_name"] for b in game_bans if b["game_id"] == v["id"] and b["team_id"] == m["team_a"]],
            bans_b=[b["hero_name"] for b in game_bans if b["game_id"] == v["id"] and b["team_id"] == m["team_b"]],
        )
    editing = None
    values = {}
    edit_bans_a = []
    edit_bans_b = []
    if editable and request.args.get("game"):
        number = integer(request.args["game"], "Số ván", 1, 5)
        editing = next((x for x in games if x["number"] == number), None)
        if editing:
            values = {
                r["student_id"]: r for r in stats if r["game_id"] == editing["id"]
            }
            edit_bans_a = [b["hero_id"] for b in game_bans if b["game_id"] == editing["id"] and b["team_id"] == m["team_a"]]
            edit_bans_b = [b["hero_id"] for b in game_bans if b["game_id"] == editing["id"] and b["team_id"] == m["team_b"]]
    prediction = predict_match_win(get_db(), m) if m["state"] != "bye" else None
    return render_template(
        "public/match.html",
        match=m,
        games=games,
        stats=stats,
        game_bans=game_bans,
        game_boards=game_boards,
        edit_bans_a=edit_bans_a,
        edit_bans_b=edit_bans_b,
        editable=editable,
        players=roster(mid) if editable else [],
        heroes=query("SELECT * FROM heroes WHERE active=1 OR id IN (SELECT hero_id FROM stats WHERE game_id=?) ORDER BY name", (editing["id"] if editing else -1,)),
        editing=editing,
        values=values,
        prediction=prediction,
        referees=query(
            "SELECT id,username FROM users WHERE role IN('organizer','referee') AND active=1"
        ),
    )


@bp.post("/api/matches/<int:mid>/check-anomaly")
def check_anomaly(mid):
    permission("result")
    m = query("SELECT * FROM matches WHERE id=?", (mid,), one=True)
    if not m:
        abort(404)
    allowed(g.user, m)
    payload = request.get_json(silent=True) or {}
    duration = payload.get("duration", 1200)
    rows = payload.get("rows", [])
    if not isinstance(rows, list):
        abort(400)
    return jsonify(check_stats_anomaly(duration, rows[:20]))


@bp.post("/matches/<int:mid>/start")
def start(mid):
    permission("result")
    with transaction() as db:
        m = db.execute("SELECT * FROM matches WHERE id=?", (mid,)).fetchone()
        require(m, "Không có trận.")
        allowed(g.user, m)
        e = db.execute(
            "SELECT status FROM events WHERE id=?", (m["event_id"],)
        ).fetchone()
        require(e["status"] == "live", "BTC cần bắt đầu giải trước.")
        require(
            m["state"] == "scheduled" and m["team_a"] and m["team_b"],
            "Trận chưa đủ hai đội hoặc đã bắt đầu.",
        )
        require(
            not db.execute(
                "SELECT 1 FROM matches WHERE next_id=? AND state NOT IN('finished','bye')",
                (mid,),
            ).fetchone(),
            "Các trận nguồn chưa hoàn tất.",
        )
        require(db.execute("SELECT 1 FROM users WHERE id=? AND active=1 AND role IN ('organizer','referee')", (m["referee_id"],)).fetchone(), "Trọng tài không còn hợp lệ; BTC cần phân công lại.")
        require(not db.execute("SELECT 1 FROM matches WHERE id<>? AND state='live' AND (referee_id=? OR team_a IN (?,?) OR team_b IN (?,?))", (mid,m["referee_id"],m["team_a"],m["team_b"],m["team_a"],m["team_b"])).fetchone(), "Đội hoặc trọng tài đang có trận chưa kết thúc. Hoàn tất trận đó trước.")
        db.execute(
            "UPDATE matches SET state='live',version=version+1 WHERE id=?", (mid,)
        )
        audit(db, g.user, "match.start", mid)
    flash("Trận đã bắt đầu.", "success")
    return redirect(url_for("match.detail", mid=mid))


def save_game(db, user, mid, version, number, winner, duration, rows, exception="", bans=None):
    m = db.execute("SELECT * FROM matches WHERE id=?", (mid,)).fetchone()
    require(m, "Không tìm thấy trận.")
    allowed(user, m)
    require(
        m["version"] == version,
        "Dữ liệu đã thay đổi. Tải lại trang trước khi lưu để tránh ghi đè.",
    )
    require(
        db.execute("SELECT status FROM events WHERE id=?", (m["event_id"],)).fetchone()[
            0
        ]
        == "live",
        "Giải chưa bắt đầu hoặc đã khóa kết quả.",
    )
    require(
        winner in (m["team_a"], m["team_b"]),
        "Đội thắng phải là một trong hai đội của trận.",
    )
    old = db.execute(
        "SELECT * FROM games WHERE match_id=? AND number=?", (mid, number)
    ).fetchone()
    existing = db.execute(
        "SELECT * FROM games WHERE match_id=? ORDER BY number", (mid,)
    ).fetchall()
    require(
        m["state"] == "live" or (old and m["state"] == "finished"),
        "Trận không cho phép nhập thêm ván.",
    )
    require(
        old or number == len(existing) + 1, "Số ván phải liên tiếp, không bỏ qua ván."
    )
    require(
        1 <= number <= m["best_of"] and 0 < duration <= 86400,
        "Số ván hoặc thời lượng không hợp lệ.",
    )
    target = (
        db.execute("SELECT * FROM matches WHERE id=?", (m["next_id"],)).fetchone()
        if m["next_id"]
        else None
    )
    require(
        not target or target["state"] == "scheduled",
        "Trận kế tiếp đã bắt đầu; không được sửa kết quả nguồn.",
    )
    require(
        len(rows) == 10 and len({r["student_id"] for r in rows}) == 10,
        "Cần chọn đúng 10 người chơi khác nhau.",
    )
    counts = {m["team_a"]: 0, m["team_b"]: 0}
    sums = {t: [0, 0] for t in counts}
    for row in rows:
        team = row["team_id"]
        require(team in counts, "Người chơi thuộc đội không tham gia trận này.")
        member = db.execute(
            "SELECT 1 FROM rosters r JOIN entries e ON e.id=r.entry_id WHERE e.event_id=? AND e.team_id=? AND r.student_id=? AND e.status='approved'",
            (m["event_id"], team, row["student_id"]),
        ).fetchone()
        require(member, "Người chơi không thuộc đội hình đã duyệt.")
        require(
            db.execute(
                "SELECT 1 FROM heroes h WHERE h.id=? AND (h.active=1 OR EXISTS (SELECT 1 FROM stats s WHERE s.game_id=? AND s.student_id=? AND s.hero_id=h.id))", (row["hero_id"], old["id"] if old else -1, row["student_id"]),
            ).fetchone(),
            "Tướng không hợp lệ.",
        )
        for name in ("kills", "deaths", "assists"):
            require(
                isinstance(row[name], int) and 0 <= row[name] <= 1000,
                "K/D/A phải là số nguyên từ 0 đến 1000.",
            )
        require(
            row.get("gold") is None or 0 <= row["gold"] <= 1000000, "Vàng không hợp lệ."
        )
        counts[team] += 1
        sums[team][0] += row["kills"]
        sums[team][1] += row["deaths"]
    require(
        all(c == 5 for c in counts.values()), "Mỗi đội phải có đúng 5 người ra sân."
    )
    a, b = m["team_a"], m["team_b"]
    mismatch = sums[a][0] != sums[b][1] or sums[b][0] != sums[a][1]
    require(
        not mismatch or (user["role"] == "organizer" and len(exception.strip()) >= 5),
        "K/D hai đội chênh lệch. BTC phải xác nhận và ghi lý do ít nhất 5 ký tự.",
    )
    sequence = {v["number"]: v["winner_id"] for v in existing}
    sequence[number] = winner
    score = {a: 0, b: 0}
    threshold = m["best_of"] // 2 + 1
    for index in sorted(sequence):
        require(
            max(score.values()) < threshold,
            "Thay đổi này tạo ván dư sau thời điểm trận đã kết thúc. Hãy giữ kết quả nhất quán.",
        )
        score[sequence[index]] += 1
    won = next((tid for tid, count in score.items() if count >= threshold), None)
    if target and won:
        conflict = db.execute(
            "SELECT * FROM matches WHERE id<>? AND state<>'bye' AND starts<? AND ends>? AND (team_a=? OR team_b=?)",
            (target["id"], target["ends"], target["starts"], won, won),
        ).fetchone()
        require(
            not conflict,
            "Lịch vòng tiếp theo trùng với trận khác của đội thắng. BTC cần điều chỉnh lịch trước.",
        )
    if old:
        gid = old["id"]
        db.execute("DELETE FROM stats WHERE game_id=?", (gid,))
        db.execute("DELETE FROM bans WHERE game_id=?", (gid,))
        db.execute(
            "UPDATE games SET winner_id=?,duration=?,exception_reason=?,author_id=? WHERE id=?",
            (winner, duration, exception.strip() if mismatch else "", user["id"], gid),
        )
    else:
        gid = db.execute(
            "INSERT INTO games(match_id,number,winner_id,duration,exception_reason,author_id) VALUES(?,?,?,?,?,?)",
            (
                mid,
                number,
                winner,
                duration,
                exception.strip() if mismatch else "",
                user["id"],
            ),
        ).lastrowid
    for row in rows:
        db.execute(
            "INSERT INTO stats VALUES(?,?,?,?,?,?,?,?)",
            (
                gid,
                row["student_id"],
                row["team_id"],
                row["hero_id"],
                row["kills"],
                row["deaths"],
                row["assists"],
                row.get("gold"),
            ),
        )
    if bans:
        seen_bans = set()
        for tid, hid in bans:
            require(tid in (a, b), "Đội cấm tướng không hợp lệ.")
            if hid in seen_bans:
                continue
            require(
                db.execute("SELECT 1 FROM heroes WHERE id=?", (hid,)).fetchone(),
                "Tướng bị cấm không hợp lệ.",
            )
            seen_bans.add(hid)
            db.execute(
                "INSERT INTO bans(game_id,team_id,hero_id) VALUES(?,?,?)",
                (gid, tid, hid),
            )
    db.execute(
        "UPDATE matches SET winner_id=?,state=?,version=version+1 WHERE id=?",
        (won, "finished" if won else "live", mid),
    )
    if target:
        db.execute(
            "UPDATE matches SET team_"
            + m["next_slot"]
            + "=?,version=version+1 WHERE id=?",
            (won, target["id"]),
        )
    audit(
        db,
        user,
        "game.update" if old else "game.create",
        gid,
        f"Ván {number}; thắng {winner}; tỷ số {score[a]}–{score[b]}; ngoại lệ: {exception if mismatch else 'không'}",
    )
    return gid


@bp.post("/matches/<int:mid>/games")
def save(mid):
    permission("result")
    f = request.form
    rows = []
    for sid_string in f.getlist("selected"):
        sid = integer(sid_string, "Người chơi", 1)
        rows.append(
            dict(
                student_id=sid,
                team_id=integer(f.get(f"team_{sid}"), "Đội", 1),
                hero_id=integer(f.get(f"hero_{sid}"), "Tướng", 1),
                kills=integer(f.get(f"k_{sid}"), "Kills", 0, 1000),
                deaths=integer(f.get(f"d_{sid}"), "Deaths", 0, 1000),
                assists=integer(f.get(f"a_{sid}"), "Assists", 0, 1000),
                gold=integer(f.get(f"g_{sid}"), "Vàng", 0, 1000000)
                if f.get(f"g_{sid}")
                else None,
            )
        )
    ban_list = []
    with transaction() as db:
        m_info = db.execute("SELECT team_a,team_b FROM matches WHERE id=?", (mid,)).fetchone()
        if m_info:
            for field, tid in [("ban_a", m_info["team_a"]), ("ban_b", m_info["team_b"])]:
                for raw in f.getlist(field)[:4]:
                    if raw:
                        ban_list.append((tid, integer(raw, "Tướng bị cấm", 1)))
        save_game(
            db,
            g.user,
            mid,
            integer(f.get("version"), "Phiên bản", 1),
            integer(f.get("number"), "Ván", 1, 5),
            integer(f.get("winner"), "Đội thắng", 1),
            integer(f.get("duration"), "Thời lượng", 1, 86400),
            rows,
            f.get("exception", "")[:500],
            bans=ban_list,
        )
    flash("Đã lưu ván, tính lại tỷ số và cập nhật nhánh đấu.", "success")
    return redirect(url_for("match.detail", mid=mid))
