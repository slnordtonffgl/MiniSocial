import os
import random

from werkzeug.security import generate_password_hash

from minisocial.db import get_db_connection, sync_post_like_counts

SNIPPETS = [
    "Привет, MiniSocial!",
    "Первый пост в демо-ленте.",
    "Пиксель-арт рулит.",
    "Trending работает!",
]


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def run_demo_seed(auto: bool = True) -> None:
    if not _as_bool(os.getenv("DEMO_SEED_ENABLED"), False):
        return
    with get_db_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        seeded = conn.execute("SELECT value FROM app_settings WHERE key='demo_seed_v1'").fetchone()
        force = _as_bool(os.getenv("DEMO_SEED_FORCE"), False)
        if seeded and seeded["value"] == "1" and not (force and not auto):
            conn.rollback()
            return
        users_count = max(2, int(os.getenv("DEMO_SEED_USERS", "5")))
        if force and not auto:
            conn.execute("DELETE FROM users WHERE username LIKE 'demo_seed_%'")
            conn.execute("DELETE FROM app_settings WHERE key='demo_seed_v1'")
        ids = []
        for i in range(users_count):
            username = f"demo_seed_{i:02d}"
            conn.execute(
                "INSERT OR IGNORE INTO users(username, password_hash, role, status) VALUES(?, ?, 'user', 'active')",
                (username, generate_password_hash("DemoSeed123!")),
            )
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            ids.append(row["id"])
        for uid in ids:
            for _ in range(random.randint(2, 5)):
                content = random.choice(SNIPPETS)
                conn.execute(
                    "INSERT INTO posts(content, author_id, author_name_snapshot, author_state) VALUES(?, ?, ?, 'active')",
                    (content, uid, f"demo_seed_{uid:02d}"),
                )
        conn.execute(
            "INSERT INTO app_settings(key, value) VALUES('demo_seed_v1', '1') ON CONFLICT(key) DO UPDATE SET value='1'"
        )
        sync_post_like_counts(conn)
        conn.commit()


if __name__ == "__main__":
    run_demo_seed(auto=False)
