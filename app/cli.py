"""Các lệnh quản trị dòng lệnh: khởi tạo quản trị viên, dữ liệu demo và sao lưu CSDL."""

import sqlite3
from getpass import getpass
from pathlib import Path
from werkzeug.security import generate_password_hash
from .db import transaction
from .seed import PERMISSIONS, seed_demo


def run_init_admin(app):
    """Tạo tài khoản quản trị viên đầu tiên cho cơ sở dữ liệu trống."""
    with app.app_context(), transaction() as db:
        if db.execute("SELECT 1 FROM users").fetchone():
            raise SystemExit("Database đã có tài khoản; không ghi đè.")
        name = input("Tên đăng nhập quản trị: ").strip().lower()
        if (
            not name
            or len(name) > 40
            or not name.isascii()
            or not all(c.isalnum() or c in "._-" for c in name)
        ):
            raise SystemExit("Tên đăng nhập không hợp lệ.")
        pw = getpass("Mật khẩu (8–128 ký tự): ")
        if not 8 <= len(pw) <= 128 or pw != getpass("Nhập lại mật khẩu: "):
            raise SystemExit("Mật khẩu không hợp lệ hoặc chưa khớp.")
        for role, permissions in PERMISSIONS.items():
            for permission in permissions:
                db.execute(
                    "INSERT OR IGNORE INTO role_permissions VALUES(?,?)",
                    (role, permission),
                )
        db.execute(
            "INSERT INTO users(username,password_hash,role) VALUES(?,?,'admin')",
            (name, generate_password_hash(pw)),
        )
    print(
        "Đã tạo quản trị. Chạy python run.py, đăng nhập và thêm khoa, lớp, tướng trong Quản trị."
    )


def run_backup(app, target_path):
    """Sao lưu cơ sở dữ liệu (SQL Server .bak hoặc tệp SQLite) sang tệp mới."""
    from .db import is_mssql, get_db

    target = Path(target_path).resolve()
    if target.exists():
        raise SystemExit("File sao lưu đã tồn tại; dùng tên mới để không ghi đè.")
    target.parent.mkdir(parents=True, exist_ok=True)
    if is_mssql(app.config):
        db_name = app.config["MSSQL_DATABASE"]
        with app.app_context():
            get_db().execute(f"BACKUP DATABASE [{db_name}] TO DISK = ?", (str(target),))
    else:
        with (
            sqlite3.connect(app.config["DATABASE"]) as source,
            sqlite3.connect(target) as destination,
        ):
            source.backup(destination)
    print("Đã sao lưu:", target)


def run_seed_demo(app):
    """Nạp dữ liệu mẫu nếu cơ sở dữ liệu chưa có tài khoản."""
    with app.app_context():
        created = seed_demo()
    print(
        "Đã tạo dữ liệu DEMO."
        if created
        else "Database đã có dữ liệu; giữ nguyên, không nạp lại."
    )
