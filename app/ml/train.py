"""Huấn luyện 2 mô hình học máy cho ARENA:
1. Dự đoán tỷ lệ thắng trận (LogisticRegression + StandardScaler)
2. Phát hiện bất thường chỉ số KDA/Vàng khi trọng tài nhập ván (LocalOutlierFactor)

Chạy: python -m app.ml.train
"""

from pathlib import Path
import random
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

MODEL_DIR = Path(__file__).parent / "models"
WIN_MODEL_PATH = MODEL_DIR / "win_model.joblib"
ANOMALY_MODEL_PATH = MODEL_DIR / "anomaly_model.joblib"


def _tao_du_lieu_tran_dau(so_mau=1200, seed=42):
    """Sinh dữ liệu trận đấu mô phỏng theo phân phối thực tế của Liên Quân Mobile."""
    rng = np.random.default_rng(seed)
    X, y = [], []
    for _ in range(so_mau):
        # Hiệu số 5 đặc trưng giữa đội A và đội B
        diff_wr = rng.normal(0.0, 0.25)        # hiệu số tỷ lệ thắng (-1..1)
        diff_kda = rng.normal(0.0, 1.4)        # hiệu số KDA trung bình
        diff_gpm = rng.normal(0.0, 95.0)       # hiệu số vàng/phút trung bình
        diff_kills = rng.normal(0.0, 1.8)      # hiệu số Kills TB/ván
        diff_h2h = rng.normal(0.0, 0.5)        # hiệu số đối đầu trực tiếp (-1..1)

        # Quy luật xác suất thắng có nhiễu thực tế
        logit = (
            4.2 * diff_wr
            + 0.75 * diff_kda
            + 0.012 * diff_gpm
            + 0.45 * diff_kills
            + 1.2 * diff_h2h
            + rng.normal(0.0, 0.45)
        )
        prob_a = 1.0 / (1.0 + np.exp(-logit))
        winner_a = int(rng.random() < prob_a)

        X.append([diff_wr, diff_kda, diff_gpm, diff_kills, diff_h2h])
        y.append(winner_a)
    return np.array(X, dtype=float), np.array(y, dtype=int)


def _tao_du_lieu_chi_so_binh_thuong(so_mau=3000, seed=42):
    """Sinh dữ liệu chỉ số 1 tuyển thủ/ván ở mức hợp lệ của Liên Quân Mobile."""
    rng = random.Random(seed)
    rows = []
    for _ in range(so_mau):
        dur_min = rng.uniform(8.0, 28.0)
        # Người chơi bình thường: K/D/A tăng dần theo thời lượng ván
        kills = max(0, int(rng.gauss(dur_min * 0.24, 2.2)))
        deaths = max(0, int(rng.gauss(dur_min * 0.22, 1.8)))
        assists = max(0, int(rng.gauss(dur_min * 0.42, 3.0)))
        gpm = max(350.0, min(1050.0, rng.gauss(660.0, 115.0)))
        kda = (kills + assists) / max(1, deaths)
        rows.append([dur_min, kills / dur_min, deaths / dur_min, assists / dur_min, gpm, kda])
    return np.array(rows, dtype=float)


def _tao_du_lieu_bat_thuong(so_mau=120, seed=99):
    """Sinh các trường hợp gõ nhầm rõ rệt để đo Precision/Recall của mô hình bất thường."""
    rng = random.Random(seed)
    rows = []
    for i in range(so_mau):
        dur_min = rng.uniform(10.0, 22.0)
        kind = i % 4
        if kind == 0:  # gõ nhầm vàng rất cao (ví dụ 80.000 thay vì 8.000)
            kills, deaths, assists, gpm = 4, 2, 6, rng.uniform(2200.0, 6000.0)
        elif kind == 1:  # gõ nhầm Kills quá cao
            kills, deaths, assists, gpm = rng.randint(28, 60), 2, 5, 700.0
        elif kind == 2:  # gõ nhầm Deaths quá cao
            kills, deaths, assists, gpm = 1, rng.randint(25, 50), 2, 520.0
        else:  # vàng quá thấp bất thường cho ván dài (ví dụ gõ thiếu số 0)
            kills, deaths, assists, gpm = 3, 2, 4, rng.uniform(10.0, 120.0)
        kda = (kills + assists) / max(1, deaths)
        rows.append([dur_min, kills / dur_min, deaths / dur_min, assists / dur_min, gpm, kda])
    return np.array(rows, dtype=float)


def train_all():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Huấn luyện mô hình dự đoán tỷ lệ thắng trận
    X, y = _tao_du_lieu_tran_dau()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    win_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=500, random_state=42)),
    ])
    win_pipe.fit(X_train, y_train)
    y_pred = win_pipe.predict(X_test)
    y_prob = win_pipe.predict_proba(X_test)[:, 1]
    win_metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "samples": int(len(X)),
    }
    joblib.dump(
        {
            "model": win_pipe,
            "metrics": win_metrics,
            "features": ["diff_win_rate", "diff_kda", "diff_gpm", "diff_kills", "diff_h2h"],
        },
        WIN_MODEL_PATH,
    )

    # 2. Huấn luyện mô hình phát hiện bất thường chỉ số KDA / Vàng (LOF)
    X_normal = _tao_du_lieu_chi_so_binh_thuong(3000, seed=42)
    anomaly_pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("lof", LocalOutlierFactor(n_neighbors=25, novelty=True, contamination=0.02)),
    ])
    anomaly_pipe.fit(X_normal)

    # Đánh giá trên tập kiểm thử gồm mẫu bình thường + mẫu gõ nhầm
    X_val_norm = _tao_du_lieu_chi_so_binh_thuong(400, seed=123)
    X_val_anom = _tao_du_lieu_bat_thuong(120, seed=99)
    X_val = np.vstack([X_val_norm, X_val_anom])
    y_true = np.array([0] * len(X_val_norm) + [1] * len(X_val_anom))
    y_flag = (anomaly_pipe.predict(X_val) == -1).astype(int)
    anom_metrics = {
        "precision": round(float(precision_score(y_true, y_flag)), 4),
        "recall": round(float(recall_score(y_true, y_flag)), 4),
        "f1": round(float(f1_score(y_true, y_flag)), 4),
        "samples": int(len(X_normal)),
    }
    joblib.dump(
        {
            "model": anomaly_pipe,
            "metrics": anom_metrics,
            "features": ["duration_min", "kills_per_min", "deaths_per_min", "assists_per_min", "gold_per_min", "kda"],
        },
        ANOMALY_MODEL_PATH,
    )

    return {"win_model": win_metrics, "anomaly_model": anom_metrics}


if __name__ == "__main__":
    results = train_all()
    print("Da huan luyen xong 2 mo hinh ML:")
    print(" - Mo hinh 1 (Du doan ty le thang):", results["win_model"])
    print(" - Mo hinh 2 (Phat hien bat thuong KDA/Vang):", results["anomaly_model"])
