"""Kiểm thử 2 mô hình học máy: dự đoán tỷ lệ thắng và phát hiện bất thường KDA/Vàng."""

from app.db import get_db
from app.ml.predictor import check_stats_anomaly, predict_match_win
from app.ml.train import train_all


def test_train_models_metrics():
    res = train_all()
    assert res["win_model"]["accuracy"] >= 0.75
    assert res["win_model"]["roc_auc"] >= 0.80
    assert res["anomaly_model"]["recall"] >= 0.90
    assert res["anomaly_model"]["precision"] >= 0.80


def test_predict_match_win_and_match_page(app, client):
    with app.app_context():
        db = get_db()
        m = db.execute("SELECT * FROM matches WHERE id=1").fetchone()
        pred = predict_match_win(db, m)
        assert pred is not None
        assert pred["prob_a"] + pred["prob_b"] == 100
        assert 5 <= pred["prob_a"] <= 95
        assert len(pred["reasons"]) >= 1

    res = client.get("/matches/1")
    assert res.status_code == 200
    assert "Dự đoán tỷ lệ thắng".encode() in res.data


def test_anomaly_detection_flags_typos_and_passes_normal():
    normal = [
        {"student_id": 1, "ign": "Kaito", "kills": 4, "deaths": 2, "assists": 6, "gold": 9800},
        {"student_id": 2, "ign": "NamLuu", "kills": 2, "deaths": 3, "assists": 8, "gold": 8400},
    ]
    out_ok = check_stats_anomaly(1080, normal)
    assert out_ok["anomalies"] == []

    bad = [
        {"student_id": 1, "ign": "Kaito", "kills": 4, "deaths": 2, "assists": 6, "gold": 85000},
        {"student_id": 2, "ign": "NamLuu", "kills": 42, "deaths": 1, "assists": 3, "gold": 9500},
    ]
    out_bad = check_stats_anomaly(900, bad)
    flagged = {a["ign"] for a in out_bad["anomalies"]}
    assert "Kaito" in flagged
    assert "NamLuu" in flagged


def test_check_anomaly_api_permissions_and_response(client, login):
    # Khách bị chặn (thiếu CSRF -> 400; có CSRF -> 401)
    assert client.post("/api/matches/1/check-anomaly", json={"duration": 900, "rows": []}).status_code == 400

    # Sinh viên không có quyền result -> 403
    token = login(4)
    res_stu = client.post(
        "/api/matches/1/check-anomaly",
        headers={"X-CSRF-Token": token["csrf"]},
        json={"duration": 900, "rows": []},
    )
    assert res_stu.status_code == 403

    # Trọng tài được phân công trận 1 -> 200 và phát hiện bất thường
    token = login(3)
    res_ref = client.post(
        "/api/matches/1/check-anomaly",
        headers={"X-CSRF-Token": token["csrf"]},
        json={
            "duration": 900,
            "rows": [
                {"student_id": 1, "ign": "Kaito", "kills": 3, "deaths": 2, "assists": 5, "gold": 90000}
            ],
        },
    )
    assert res_ref.status_code == 200
    data = res_ref.get_json()
    assert data["checked"] == 1
    assert len(data["anomalies"]) == 1
    assert data["anomalies"][0]["ign"] == "Kaito"
