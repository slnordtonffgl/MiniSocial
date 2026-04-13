from flask import g

from minisocial.config import TRENDING_DECAY_PER_HOUR, TRENDING_LIKE_WEIGHT
from minisocial.db import get_db_connection


def count_master_accounts() -> int:
    with get_db_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role='master'").fetchone()
        return row["c"]


def attach_post_galleries(posts: list[dict]) -> None:
    if not posts:
        return
    ids = [p["id"] for p in posts]
    placeholders = ",".join("?" for _ in ids)
    query = f"""
        SELECT post_id, position, image_mime, image_url, image_blob
        FROM post_images
        WHERE post_id IN ({placeholders})
        ORDER BY post_id, position
    """
    with get_db_connection() as conn:
        rows = conn.execute(query, ids).fetchall()
    by_post: dict[int, list] = {}
    for row in rows:
        by_post.setdefault(row["post_id"], []).append(
            {
                "position": row["position"],
                "has_blob": bool(row["image_blob"]),
                "image_url": row["image_url"],
                "image_mime": row["image_mime"],
            }
        )
    for post in posts:
        post["gallery"] = by_post.get(post["id"], [])


def fetch_posts(feed_type: str = "newest") -> list[dict]:
    user_id = g.current_user["id"] if g.get("current_user") else -1
    base = """
        SELECT
            p.*,
            COALESCE(u.username, p.author_name_snapshot, 'unknown') AS display_author,
            CASE WHEN u.avatar_blob IS NOT NULL THEN 1 ELSE 0 END AS author_has_avatar,
            CASE WHEN ul.id IS NULL THEN 0 ELSE 1 END AS liked_by_current_user
        FROM posts p
        LEFT JOIN users u ON u.id = p.author_id
        LEFT JOIN post_likes ul ON ul.post_id = p.id AND ul.user_id = ?
    """
    if feed_type == "trending":
        query = f"""
            SELECT *,
                ROUND(
                    likes * {TRENDING_LIKE_WEIGHT}
                    - (julianday('now') - julianday(created_at)) * 24 * {TRENDING_DECAY_PER_HOUR},
                    2
                ) AS trending_score
            FROM ({base}) AS feed_data
            ORDER BY trending_score DESC, created_at DESC, id DESC
        """
    else:
        query = f"""
            SELECT *, NULL AS trending_score
            FROM ({base}) AS feed_data
            ORDER BY created_at DESC, id DESC
        """
    with get_db_connection() as conn:
        rows = conn.execute(query, (user_id,)).fetchall()
    posts = [dict(row) for row in rows]
    attach_post_galleries(posts)
    return posts


def toggle_post_like(post_id: int, user_id: int) -> tuple[bool, int] | tuple[None, None]:
    with get_db_connection() as conn:
        post = conn.execute("SELECT id, likes FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not post:
            return None, None
        exists = conn.execute(
            "SELECT id FROM post_likes WHERE post_id = ? AND user_id = ?",
            (post_id, user_id),
        ).fetchone()
        if exists:
            conn.execute("DELETE FROM post_likes WHERE id = ?", (exists["id"],))
            conn.execute("UPDATE posts SET likes = MAX(likes - 1, 0) WHERE id = ?", (post_id,))
            liked = False
        else:
            conn.execute("INSERT INTO post_likes(post_id, user_id) VALUES(?, ?)", (post_id, user_id))
            conn.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
            liked = True
        row = conn.execute("SELECT likes FROM posts WHERE id = ?", (post_id,)).fetchone()
        conn.commit()
    return liked, row["likes"]
