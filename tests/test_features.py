"""Kiểm thử bổ sung cho các màn hình mới (UI10, UI23, UI30) và bộ lọc nhật ký."""

from app.db import get_db


def test_teams_directory_public_and_hides_mssv(client):
    res = client.get("/teams")
    assert res.status_code == 200
    assert b"HCMUE Phoenix" in res.data
    assert b"PHX" in res.data
    assert b"DEMO001" not in res.data
    assert b"GAME001" not in res.data


def test_my_matches_permissions_and_grouping(client, login):
    assert client.get("/my-matches").status_code == 401

    login(4)  # student
    assert client.get("/my-matches").status_code == 403

    login(1)  # admin
    assert client.get("/my-matches").status_code == 403

    login(3)  # referee
    res = client.get("/my-matches")
    assert res.status_code == 200
    assert "Đang diễn ra".encode() in res.data
    assert "Sắp tới".encode() in res.data
    assert "Đã xong".encode() in res.data
    assert b"/matches/1" in res.data

    login(2)  # organizer
    assert client.get("/my-matches").status_code == 200


def test_admin_permission_matrix_displayed(client, login):
    login(1)
    res = client.get("/admin")
    assert res.status_code == 200
    assert "Phân quyền theo vai trò".encode() in res.data
    assert "role_permissions".encode() in res.data
    assert "Điều hành giải đấu".encode() in res.data


def test_audit_action_filter(client, login, app):
    login(1)
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO audit(user_id,action,entity,detail,created) VALUES(1,'user.update','4','student:1','2026-01-01T00:00')"
        )
        db.commit()
    res = client.get("/audit?action=user.update")
    assert res.status_code == 200
    assert b"<td><code>user.update</code></td>" in res.data
    assert b"<td><code>schedule.create</code></td>" not in res.data


def test_team_color_filter_deterministic(app):
    fn = app.jinja_env.filters["team_color"]
    c1 = fn("HCMUE Phoenix")
    c2 = fn("HCMUE Phoenix")
    assert c1 == c2
    assert c1.startswith("team-color-")
    assert 0 <= int(c1.split("-")[-1]) <= 7
