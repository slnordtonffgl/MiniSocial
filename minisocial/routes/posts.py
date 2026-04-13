import base64
from urllib.parse import urlparse

from flask import flash, g, jsonify, redirect, request, url_for

from minisocial.auth import current_user_can_manage_post, login_required
from minisocial.config import (
    ALLOWED_IMAGE_MIME_TYPES,
    MAX_IMAGES_PER_POST,
    MAX_IMAGE_URL_LENGTH,
    MAX_POST_CONTENT_LENGTH,
    MAX_POST_IMAGE_BYTES,
)
from minisocial.db import get_db_connection
from minisocial.services.feed import toggle_post_like


def _is_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _normalize_http_url(value: str) -> str:
    raw = value.strip()
    if raw and not raw.lower().startswith(("http://", "https://")):
        raw = f"https://{raw}"
    return raw


def register_routes(app):
    @app.post("/create-post")
    @login_required
    def create_post():
        content = request.form.get("content", "").strip()
        if len(content) > MAX_POST_CONTENT_LENGTH:
            flash("Некорректная длина текста поста.", "error")
            return redirect(url_for("feed_newest"))

        gallery_count_raw = request.form.get("gallery_count", "0")
        try:
            gallery_count = max(0, min(int(gallery_count_raw), MAX_IMAGES_PER_POST))
        except ValueError:
            gallery_count = 0

        gallery_rows = []
        for slot in range(gallery_count):
            kind = request.form.get(f"gallery_slot_{slot}_kind", "").strip()
            if kind == "url":
                url = _normalize_http_url(request.form.get(f"gallery_url_{slot}", ""))
                if not url or len(url) > MAX_IMAGE_URL_LENGTH or not _is_http_url(url):
                    flash("Один из URL изображений некорректен.", "error")
                    return redirect(url_for("feed_newest"))
                gallery_rows.append((slot, None, None, url))
            elif kind == "file":
                f = request.files.get(f"gallery_file_{slot}")
                if not f or not f.filename:
                    flash("Один из слотов галереи не содержит файл.", "error")
                    return redirect(url_for("feed_newest"))
                payload = f.read()
                if len(payload) > MAX_POST_IMAGE_BYTES:
                    flash("Файл изображения превышает допустимый размер.", "error")
                    return redirect(url_for("feed_newest"))
                mime = f.mimetype or "application/octet-stream"
                if mime not in ALLOWED_IMAGE_MIME_TYPES:
                    flash("Недопустимый тип файла изображения.", "error")
                    return redirect(url_for("feed_newest"))
                payload_b64 = base64.b64encode(payload).decode("ascii")
                gallery_rows.append((slot, payload_b64, mime, None))
            else:
                flash("Некорректный тип элемента галереи.", "error")
                return redirect(url_for("feed_newest"))

        if not content and not gallery_rows:
            flash("Добавьте текст или хотя бы одно изображение.", "error")
            return redirect(url_for("feed_newest"))

        with get_db_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO posts(content, author_id, author_name_snapshot, author_state)
                VALUES (?, ?, ?, 'active')
                """,
                (content, g.current_user["id"], g.current_user["username"]),
            )
            post_id = cur.lastrowid
            for slot, blob, mime, url in gallery_rows:
                conn.execute(
                    """
                    INSERT INTO post_images(post_id, position, image_blob, image_mime, image_url)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (post_id, slot, blob, mime, url),
                )
            conn.commit()
        flash("Пост опубликован.", "success")
        return redirect(url_for("feed_newest"))

    @app.post("/delete-post/<int:post_id>")
    @login_required
    def delete_post(post_id: int):
        with get_db_connection() as conn:
            post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
            if not current_user_can_manage_post(post):
                flash("Нет прав на удаление поста.", "error")
                return redirect(url_for("feed_newest"))
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
            conn.commit()
        flash("Пост удален.", "success")
        return redirect(url_for("feed_newest"))

    @app.post("/like-post/<int:post_id>")
    @login_required
    def like_post(post_id: int):
        toggle_post_like(post_id, g.current_user["id"])
        return redirect(request.referrer or url_for("feed_newest"))

    @app.post("/api/posts/<int:post_id>/like")
    @login_required
    def like_post_api(post_id: int):
        liked, likes = toggle_post_like(post_id, g.current_user["id"])
        if liked is None:
            return jsonify({"ok": False}), 404
        return jsonify({"ok": True, "liked": liked, "likes": likes})
