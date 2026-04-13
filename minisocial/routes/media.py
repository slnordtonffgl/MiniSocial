import base64

from flask import Response, abort, g, redirect, request, url_for

from minisocial.auth import login_required
from minisocial.config import ALLOWED_IMAGE_MIME_TYPES, AVATAR_MIME, MAX_AVATAR_BYTES, MAX_IMAGES_PER_POST, PIXEL_ART_SIZE
from minisocial.db import get_db_connection, validate_png_dimensions


def register_routes(app):
    @app.get("/user-avatar/<int:user_id>")
    def user_avatar(user_id: int):
        with get_db_connection() as conn:
            row = conn.execute(
                "SELECT avatar_blob, avatar_mime, status FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        if not row or not row["avatar_blob"] or row["status"] != "active" or row["avatar_mime"] != AVATAR_MIME:
            abort(404)
        blob = row["avatar_blob"]
        if isinstance(blob, str):
            try:
                blob = base64.b64decode(blob)
            except Exception:
                abort(404)
        return Response(
            blob,
            mimetype=AVATAR_MIME,
            headers={"Cache-Control": "private, no-cache"},
        )

    @app.post("/profile/avatar")
    @login_required
    def upload_avatar():
        f = request.files.get("avatar")
        if not f or not f.filename:
            return redirect(url_for("feed_newest"))
        payload = f.read()
        if len(payload) > MAX_AVATAR_BYTES or f.mimetype != AVATAR_MIME:
            return redirect(url_for("feed_newest"))
        if not validate_png_dimensions(payload, PIXEL_ART_SIZE, PIXEL_ART_SIZE):
            return redirect(url_for("feed_newest"))
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE users SET avatar_blob = ?, avatar_mime = ? WHERE id = ?",
                (payload, AVATAR_MIME, g.current_user["id"]),
            )
            conn.commit()
        return redirect(url_for("feed_newest"))

    @app.get("/post-image/<int:post_id>/<int:slot>")
    def post_image(post_id: int, slot: int):
        if slot < 0 or slot >= MAX_IMAGES_PER_POST:
            abort(404)
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT pi.image_blob, pi.image_mime, p.author_state
                FROM post_images pi
                JOIN posts p ON p.id = pi.post_id
                WHERE pi.post_id = ? AND pi.position = ?
                """,
                (post_id, slot),
            ).fetchone()
        if (
            not row
            or not row["image_blob"]
            or row["image_mime"] not in ALLOWED_IMAGE_MIME_TYPES
            or row["author_state"] != "active"
        ):
            abort(404)
        image_blob = row["image_blob"]
        if isinstance(image_blob, str):
            try:
                image_blob = base64.b64decode(image_blob)
            except Exception:
                abort(404)
        return Response(
            image_blob,
            mimetype=row["image_mime"],
            headers={"Cache-Control": "public, max-age=3600"},
        )
