import sqlite3
import struct
from pathlib import Path

from flask import current_app
from werkzeug.security import generate_password_hash

from .config import AVATAR_MIME, MASTER_ADMIN_PASSWORD, MASTER_ADMIN_USERNAME, REGISTRATION_ENABLED_DEFAULT


def get_db_connection() -> sqlite3.Connection:
    db_path = current_app.config["DATABASE_PATH"]
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def validate_png_dimensions(data: bytes, width: int, height: int) -> bool:
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    if data[12:16] != b"IHDR":
        return False
    w, h = struct.unpack(">II", data[16:24])
    return w == width and h == height


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            avatar_blob BLOB,
            avatar_mime TEXT
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            likes INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            author_id INTEGER,
            author_name_snapshot TEXT,
            author_state TEXT NOT NULL DEFAULT 'active',
            content_backup TEXT,
            image_blob BLOB,
            image_mime TEXT,
            image_url TEXT,
            FOREIGN KEY(author_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS post_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, user_id),
            FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS post_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            image_blob BLOB,
            image_mime TEXT,
            image_url TEXT,
            UNIQUE(post_id, position),
            FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE
        );
        """
    )


def _ensure_registration_setting(conn: sqlite3.Connection) -> None:
    exists = conn.execute("SELECT value FROM app_settings WHERE key = 'registration_enabled'").fetchone()
    if exists is None:
        conn.execute(
            "INSERT INTO app_settings(key, value) VALUES('registration_enabled', ?)",
            ("1" if REGISTRATION_ENABLED_DEFAULT else "0",),
        )


def _ensure_master_user(conn: sqlite3.Connection) -> None:
    masters = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'master'").fetchone()["c"]
    if masters == 0:
        conn.execute(
            """
            INSERT INTO users(username, password_hash, role, status, avatar_mime)
            VALUES(?, ?, 'master', 'active', ?)
            """,
            (MASTER_ADMIN_USERNAME, generate_password_hash(MASTER_ADMIN_PASSWORD), AVATAR_MIME),
        )


def sync_post_like_counts(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        UPDATE posts
        SET likes = (
            SELECT COUNT(*)
            FROM post_likes
            WHERE post_likes.post_id = posts.id
        )
        """
    )


def init_db() -> None:
    with get_db_connection() as conn:
        _create_tables(conn)
        conn.execute("UPDATE users SET role='master' WHERE role='master_admin'")
        _ensure_registration_setting(conn)
        _ensure_master_user(conn)
        sync_post_like_counts(conn)
        conn.commit()
