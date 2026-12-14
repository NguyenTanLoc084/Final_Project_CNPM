"""Kiểm thử danh sách 130 tướng, lưu lượt cấm và trang thống kê /heroes."""

from app.db import get_db
from app.reports import hero_stats
from app.seed import HEROES


def test_130_unique_heroes_seeded(app):
    assert len(HEROES) == 130
    assert len(set(HEROES)) == 130
    with app.app_context():
        count = get_db().execute("SELECT COUNT(*) FROM heroes").fetchone()[0]
        assert count == 130


def test_heroes_page_and_event_filter(client):
    res = client.get("/heroes")
    assert res.status_code == 200
    assert "130 tướng".encode() in res.data
    assert b"Florentino" in res.data
    assert b"Valhein" in res.data
    assert b"DEMO001" not in res.data

    res_ev = client.get("/heroes?event_id=4")
    assert res_ev.status_code == 200
    assert "Giải Mùa Xuân HCMUE 2026".encode() in res_ev.data


def test_hero_stats_includes_picks_bans_and_winrate(app):
    with app.app_context():
        rows, total_games = hero_stats(4)
        assert len(rows) == 130
        assert total_games == 6
        banned = [r for r in rows if r["bans"] > 0]
        assert len(banned) > 0
        assert any(r["ban_rate"] == 100.0 for r in banned)
        picked = [r for r in rows if r["picks"] > 0]
        assert len(picked) > 0
        assert all(r["win_rate"] is not None for r in picked)
    with app.test_request_context():
        fn = app.jinja_env.filters["hero_img"]
        assert all(fn(name) for name in HEROES)
