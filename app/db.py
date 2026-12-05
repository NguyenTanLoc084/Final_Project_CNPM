"""Kết nối SQL Server (mặc định) hoặc SQLite, giao dịch nguyên tử, nhật ký và thông báo."""

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from flask import g, current_app

try:
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")


def is_mssql(config=None):
    cfg = config if config is not None else current_app.config
    return cfg.get("DB_BACKEND", "mssql") == "mssql"


def _conn_str(cfg, database=None):
    driver = cfg.get("MSSQL_DRIVER", "ODBC Driver 18 for SQL Server")
    server = cfg.get("MSSQL_SERVER", "localhost")
    db_name = database or cfg.get("MSSQL_DATABASE", "ARENA")
    user = cfg.get("MSSQL_USER", "")
    password = cfg.get("MSSQL_PASSWORD", "")
    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server}",
        f"DATABASE={db_name}",
        "TrustServerCertificate=yes",
    ]
    if user:
        parts.append(f"UID={user}")
        parts.append(f"PWD={password}")
    else:
        parts.append("Trusted_Connection=yes")
    return ";".join(parts) + ";"


def ensure_mssql_database(cfg):
    """Tạo CSDL trên SQL Server nếu chưa tồn tại (an toàn khi chạy lặp lại)."""
    if pyodbc is None:
        raise RuntimeError("Thiếu thư viện pyodbc. Chạy: pip install pyodbc")
    db_name = cfg.get("MSSQL_DATABASE", "ARENA")
    if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise ValueError(f"Tên cơ sở dữ liệu không hợp lệ: {db_name}")
    conn = pyodbc.connect(_conn_str(cfg, database="master"), autocommit=True, timeout=15)
    try:
        cur = conn.cursor()
        exists = cur.execute(
            "SELECT 1 FROM sys.databases WHERE name = ?", (db_name,)
        ).fetchone()
        if not exists:
            cur.execute(f"CREATE DATABASE [{db_name}]")
    finally:
        conn.close()


class DbRow(dict):
    """Dòng kết quả hỗ trợ truy cập cả theo tên cột row['col'], thuộc tính row.col và chỉ số row[0]."""

    __slots__ = ("_values",)

    def __init__(self, columns, values):
        super().__init__(zip(columns, values))
        self._values = tuple(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)

    def __getattr__(self, name):
        try:
            return super().__getitem__(name)
        except KeyError:
            raise AttributeError(name) from None


def _translate_tsql(sql, args):
    """Chuyển đổi các cú pháp đặc thù SQLite (LIMIT/OFFSET, INSERT OR IGNORE) sang T-SQL."""
    s = sql.strip()
    params = tuple(args)

    # INSERT OR IGNORE INTO role_permissions VALUES(?,?)
    if s.upper().startswith("INSERT OR IGNORE INTO ROLE_PERMISSIONS"):
        s = (
            "IF NOT EXISTS (SELECT 1 FROM role_permissions WHERE role=? AND permission=?) "
            "INSERT INTO role_permissions(role, permission) VALUES(?,?)"
        )
        return s, params + params

    # LIMIT N OFFSET ?  ->  OFFSET ? ROWS FETCH NEXT N ROWS ONLY
    m_off = re.search(r"\bLIMIT\s+(\d+)\s+OFFSET\s+\?\s*$", s, flags=re.IGNORECASE)
    if m_off:
        n = m_off.group(1)
        s = s[: m_off.start()] + f"OFFSET ? ROWS FETCH NEXT {n} ROWS ONLY"
        return s, params

    # LIMIT N (không có OFFSET) -> SELECT TOP N ...
    m_lim = re.search(r"\bLIMIT\s+(\d+)\s*$", s, flags=re.IGNORECASE)
    if m_lim and re.match(r"^\s*SELECT\b", s, flags=re.IGNORECASE):
        n = m_lim.group(1)
        s = re.sub(r"^\s*SELECT\s+", f"SELECT TOP {n} ", s[: m_lim.start()], count=1, flags=re.IGNORECASE)
        return s, params

    return s, params


class MssqlCursor:
    """Wrapper cursor pyodbc trả về DbRow và cung cấp thuộc tính lastrowid."""

    def __init__(self, raw_cursor, lastrowid=None):
        self._cur = raw_cursor
        self.lastrowid = lastrowid
        self.rowcount = raw_cursor.rowcount
        self._cols = [d[0] for d in raw_cursor.description] if raw_cursor.description else []

    def fetchone(self):
        if not self._cols:
            return None
        row = self._cur.fetchone()
        return DbRow(self._cols, row) if row is not None else None

    def fetchall(self):
        if not self._cols:
            return []
        return [DbRow(self._cols, r) for r in self._cur.fetchall()]

    def __iter__(self):
        return iter(self.fetchall())


class MssqlConnection:
    """Wrapper kết nối SQL Server giữ giao diện tương thích với sqlite3.Connection."""

    def __init__(self, raw_conn):
        self._conn = raw_conn

    def execute(self, sql, args=()):
        tsql, params = _translate_tsql(sql, args)
        cur = self._conn.cursor()
        cur.execute(tsql, params)
        lastrowid = None
        if re.match(r"^\s*INSERT\b", tsql, flags=re.IGNORECASE):
            id_cur = self._conn.cursor()
            row = id_cur.execute("SELECT CAST(@@IDENTITY AS BIGINT)").fetchone()
            if row and row[0] is not None:
                lastrowid = int(row[0])
            id_cur.close()
        return MssqlCursor(cur, lastrowid=lastrowid)

    def executescript(self, script):
        cur = self._conn.cursor()
        # Tách từng lệnh bằng dấu ; kết thúc dòng để chạy từng khối IF ... CREATE ...
        for stmt in re.split(r";\s*(?:\r?\n|$)", script):
            cleaned = "\n".join(
                line for line in stmt.splitlines() if not line.strip().startswith("--")
            ).strip()
            if cleaned:
                cur.execute(cleaned)
        cur.close()

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def get_db():
    if "db" not in g:
        if is_mssql():
            if pyodbc is None:
                raise RuntimeError("Thiếu thư viện pyodbc. Chạy: pip install pyodbc")
            raw = pyodbc.connect(_conn_str(current_app.config), autocommit=True, timeout=15)
            g.db = MssqlConnection(raw)
        else:
            g.db = sqlite3.connect(
                current_app.config["DATABASE"], timeout=15, isolation_level=None
            )
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys=ON")
            g.db.execute("PRAGMA journal_mode=WAL")
            g.db.execute("PRAGMA busy_timeout=15000")
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


@contextmanager
def transaction():
    db = get_db()
    if is_mssql():
        prev = db._conn.autocommit
        db._conn.autocommit = False
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        else:
            db.commit()
        finally:
            db._conn.autocommit = prev
    else:
        db.execute("BEGIN IMMEDIATE")
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        else:
            db.commit()


def audit(db, user, action, entity, detail=""):
    db.execute(
        "INSERT INTO audit(user_id,action,entity,detail,created) VALUES(?,?,?,?,?)",
        (user["id"], action, str(entity), detail, now()),
    )


def notify(db, user_id, message):
    db.execute(
        "INSERT INTO notifications(user_id,message,created) VALUES(?,?,?)",
        (user_id, message, now()),
    )
