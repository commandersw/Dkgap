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
