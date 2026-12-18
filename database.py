"""SQLite storage for Dkgap."""
import sqlite3
from pathlib import Path
from config import DATABASE_PATH


def connect():
    path = Path(DATABASE_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                display_name TEXT NOT NULL DEFAULT '',
                is_banned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Safe migration for databases created by earlier versions.
        columns = {
            row["name"] for row in db.execute("PRAGMA table_info(users)")
        }
        if "is_banned" not in columns:
            db.execute(
                "ALTER TABLE users ADD COLUMN is_banned INTEGER NOT NULL DEFAULT 0"
            )


def get_user(user_id: int):
    with connect() as db:
        return db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()


def save_name(user_id: int, display_name: str):
    with connect() as db:
        db.execute(
            """INSERT INTO users (user_id, display_name)
               VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET display_name=excluded.display_name""",
            (user_id, display_name),
        )


def create_ticket(user_id: int, message: str) -> int:
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO tickets (user_id, message) VALUES (?, ?)",
            (user_id, message),
        )
        return int(cursor.lastrowid)


def get_ticket(ticket_id: int):
    with connect() as db:
        return db.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()


def create_post(user_id: int, body: str) -> int:
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO posts (user_id, body) VALUES (?, ?)",
            (user_id, body),
        )
        return int(cursor.lastrowid)


def get_post(post_id: int):
    with connect() as db:
        return db.execute(
            "SELECT * FROM posts WHERE id = ?", (post_id,)
        ).fetchone()


def list_pending_posts(limit: int = 20):
    with connect() as db:
        return db.execute(
            "SELECT * FROM posts WHERE status='pending' ORDER BY id LIMIT ?",
            (limit,),
        ).fetchall()


def review_post(post_id: int, status: str):
    if status not in {"approved", "rejected"}:
        raise ValueError("Invalid post status")
    with connect() as db:
        cursor = db.execute(
            """UPDATE posts SET status=?, reviewed_at=CURRENT_TIMESTAMP
               WHERE id=? AND status='pending'""",
            (status, post_id),
        )
        return cursor.rowcount > 0


def create_report(reporter_id: int, post_id: int, reason: str) -> int:
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO reports (reporter_id, post_id, reason) VALUES (?, ?, ?)",
            (reporter_id, post_id, reason),
        )
        return int(cursor.lastrowid)


def list_open_reports(limit: int = 20):
    with connect() as db:
        return db.execute(
            "SELECT * FROM reports WHERE status='open' ORDER BY id LIMIT ?",
            (limit,),
        ).fetchall()


def set_banned(user_id: int, banned: bool):
    with connect() as db:
        db.execute(
            """INSERT INTO users (user_id, is_banned) VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET is_banned=excluded.is_banned""",
            (user_id, int(banned)),
        )


def is_banned(user_id: int) -> bool:
    user = get_user(user_id)
    return bool(user and user["is_banned"])
