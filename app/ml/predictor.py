"""Nạp 2 mô hình học máy (.joblib) để dự đoán tỷ lệ thắng trận và kiểm tra bất thường KDA/Vàng."""

from functools import lru_cache
import numpy as np
import joblib
from .train import WIN_MODEL_PATH, ANOMALY_MODEL_PATH, train_all


@lru_cache(maxsize=1)
def _load_models():
    if not WIN_MODEL_PATH.exists() or not ANOMALY_MODEL_PATH.exists():
        train_all()
    return joblib.load(WIN_MODEL_PATH), joblib.load(ANOMALY_MODEL_PATH)


def _team_history(db, team_id):
    """Tổng hợp tỷ lệ thắng, KDA, vàng/phút và Kills TB từ lịch sử các trận đã đấu."""
    m_row = db.execute(
        """SELECT
            COUNT(*) total,
            SUM(CASE WHEN winner_id=? THEN 1 ELSE 0 END) wins
        FROM matches
        WHERE state='finished' AND (team_a=? OR team_b=?)""",
        (team_id, team_id, team_id),
    ).fetchone()
    total_matches = int(m_row["total"] or 0)
    wins = int(m_row["wins"] or 0)
    win_rate = (wins / total_matches) if total_matches > 0 else 0.5

    s_row = db.execute(
        """SELECT
            COUNT(*) rows_n,
            COALESCE(SUM(c.kills), 0) k,
            COALESCE(SUM(c.deaths), 0) d,
            COALESCE(SUM(c.assists), 0) a,
            COALESCE(SUM(CASE WHEN c.gold IS NOT NULL THEN 1.0 * c.gold / (CASE WHEN g.duration > 60 THEN g.duration / 60.0 ELSE 1.0 END) ELSE 660.0 END), 0) gpm_sum
        FROM stats c
        JOIN games g ON g.id = c.game_id
        WHERE c.team_id=?""",
        (team_id,),
    ).fetchone()
    n = int(s_row["rows_n"] or 0)
    if n == 0:
        return dict(matches=total_matches, win_rate=win_rate, kda=3.0, gpm=660.0, avg_kills=3.0)
    k = float(s_row["k"] or 0)
    d = float(s_row["d"] or 0)
    a = float(s_row["a"] or 0)
    return dict(
        matches=total_matches,
        win_rate=win_rate,
        kda=(k + a) / max(1.0, d),
        gpm=float(s_row["gpm_sum"] or 0) / n,
        avg_kills=k / n,
    )


def predict_match_win(db, match):
    """Dự đoán xác suất thắng của đội A và đội B trước/trong trận."""
    team_a, team_b = match["team_a"], match["team_b"]
    if not team_a or not team_b:
        return None

    win_bundle, _ = _load_models()
    model = win_bundle["model"]

    ha = _team_history(db, team_a)
    hb = _team_history(db, team_b)

    h2h = db.execute(
        """SELECT
            SUM(CASE WHEN winner_id=? THEN 1 ELSE 0 END) wa,
            SUM(CASE WHEN winner_id=? THEN 1 ELSE 0 END) wb
        FROM matches
        WHERE state='finished'
          AND ((team_a=? AND team_b=?) OR (team_a=? AND team_b=?))""",
        (team_a, team_b, team_a, team_b, team_b, team_a),
    ).fetchone()
    wa = int(h2h["wa"] or 0)
    wb = int(h2h["wb"] or 0)
    diff_h2h = (wa - wb) / max(1, wa + wb) if (wa + wb) > 0 else 0.0

    feats = np.array([[
        ha["win_rate"] - hb["win_rate"],
        ha["kda"] - hb["kda"],
        ha["gpm"] - hb["gpm"],
        ha["avg_kills"] - hb["avg_kills"],
        diff_h2h,
    ]], dtype=float)

    prob_a = float(model.predict_proba(feats)[0][1])
    pct_a = max(5, min(95, int(round(prob_a * 100))))
    pct_b = 100 - pct_a

    # Tạo 2-3 nhận xét ngắn giải thích vì sao mô hình đánh giá nghiêng về đội nào
    reasons = []
    if abs(ha["win_rate"] - hb["win_rate"]) >= 0.05:
        reasons.append(f"Tỷ lệ thắng lịch sử: {int(ha['win_rate']*100)}% vs {int(hb['win_rate']*100)}%")
    if abs(ha["kda"] - hb["kda"]) >= 0.3:
        reasons.append(f"KDA trung bình: {ha['kda']:.2f} vs {hb['kda']:.2f}")
    if abs(ha["gpm"] - hb["gpm"]) >= 30:
        reasons.append(f"Vàng/phút TB: {int(ha['gpm'])} vs {int(hb['gpm'])}")
    if not reasons:
        reasons.append("Hai đội cân bằng về dữ liệu lịch sử hiện có")

    return dict(
        prob_a=pct_a,
        prob_b=pct_b,
        reasons=reasons,
        metrics=win_bundle["metrics"],
    )


def check_stats_anomaly(duration_sec, rows):
    """Kiểm tra danh sách chỉ số tuyển thủ của 1 ván bằng IsolationForest."""
    _, anom_bundle = _load_models()
    model = anom_bundle["model"]

    dur_min = max(1.0, float(duration_sec or 1200) / 60.0)
    warnings = []

    for r in rows:
        kills = int(r.get("kills", 0) or 0)
        deaths = int(r.get("deaths", 0) or 0)
        assists = int(r.get("assists", 0) or 0)
        gold_raw = r.get("gold")
        has_gold = gold_raw not in (None, "")
        gpm = (float(gold_raw) / dur_min) if has_gold else 660.0
        kda = (kills + assists) / max(1, deaths)

        vec = np.array([[
            dur_min,
            kills / dur_min,
            deaths / dur_min,
            assists / dur_min,
            gpm,
            kda,
        ]], dtype=float)

        is_anomaly = int(model.predict(vec)[0]) == -1
        if is_anomaly:
            details = []
            if has_gold and gpm > 1300:
                details.append(f"vàng/phút rất cao ({int(gpm)}/phút)")
            elif has_gold and gpm < 250:
                details.append(f"vàng/phút rất thấp ({int(gpm)}/phút)")
            if kills / dur_min > 1.2:
                details.append(f"Kills cao ({kills} trong {dur_min:.0f} phút)")
            if deaths / dur_min > 1.1:
                details.append(f"Deaths cao ({deaths} trong {dur_min:.0f} phút)")
            if not details:
                details.append(f"tổ hợp K/D/A ({kills}/{deaths}/{assists}) khác thường so với thời lượng {dur_min:.0f} phút")
            warnings.append(dict(
                ign=r.get("ign") or f"ID #{r.get('student_id')}",
                reason=", ".join(details),
            ))

    return dict(
        anomalies=warnings,
        checked=len(rows),
        metrics=anom_bundle["metrics"],
    )
