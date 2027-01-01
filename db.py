"""SQLite storage for bot users, newsletter opt-ins and simple stats."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "bot.db"


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_seen TEXT DEFAULT CURRENT_TIMESTAMP,
                last_seen TEXT DEFAULT CURRENT_TIMESTAMP,
                newsletter INTEGER DEFAULT 0,
                qr_count INTEGER DEFAULT 0,
                blocked INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)"
        )


def register_user(user_id: int, username: str | None) -> None:
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, username) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                last_seen = CURRENT_TIMESTAMP,
                blocked = 0
            """,
            (user_id, username),
        )


def increment_qr(user_id: int) -> int:
    with _conn() as conn:
        conn.execute(
            "UPDATE users SET qr_count = qr_count + 1 WHERE user_id = ?",
            (user_id,),
        )
        row = conn.execute(
            "SELECT qr_count FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        return int(row["qr_count"]) if row else 0


def set_newsletter(user_id: int, subscribed: bool) -> None:
    with _conn() as conn:
        conn.execute(
            "UPDATE users SET newsletter = ? WHERE user_id = ?",
            (1 if subscribed else 0, user_id),
        )


def is_subscribed(user_id: int) -> bool:
    with _conn() as conn:
        row = conn.execute(
            "SELECT newsletter FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        return bool(row and row["newsletter"])


def subscribers() -> list[int]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT user_id FROM users WHERE newsletter = 1 AND blocked = 0"
        ).fetchall()
        return [int(r["user_id"]) for r in rows]


def mark_blocked(user_id: int) -> None:
    with _conn() as conn:
        conn.execute("UPDATE users SET blocked = 1 WHERE user_id = ?", (user_id,))


def stats() -> dict[str, int]:
    with _conn() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS users,
                   COALESCE(SUM(newsletter), 0) AS subscribers,
                   COALESCE(SUM(qr_count), 0) AS qr_total
            FROM users
            """
        ).fetchone()
        return {k: int(row[k]) for k in row.keys()}


def get_meta(key: str) -> str | None:
    with _conn() as conn:
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None


def set_meta(key: str, value: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
