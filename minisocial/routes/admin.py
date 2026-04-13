from flask import flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from minisocial.auth import admin_or_master_required, master_required
from minisocial.config import USERNAME_PATTERN
from minisocial.db import get_db_connection
from minisocial.routes.accounts import is_registration_enabled
from minisocial.services.feed import count_master_accounts


def _can_manage_actor(target, actor) -> bool:
    if target["id"] == actor["id"]:
        return False
    if target["role"] == "master":
        return False
    if actor["role"] == "admin" and target["role"] != "user":
        return False
    return actor["role"] in {"admin", "master"}


def register_routes(app):
    @app.get("/admin")
    @admin_or_master_required
    def admin_panel():
        with get_db_connection() as conn:
            users = conn.execute(
                """
                SELECT * FROM users
                ORDER BY
                    CASE role WHEN 'master' THEN 0 WHEN 'admin' THEN 1 ELSE 2 END,
                    username
                """
            ).fetchall()
        return render_template(
            "admin.html",
            users=users,
            registration_enabled=is_registration_enabled(),
            can_manage_master_controls=(g.current_user["role"] == "master"),
        )

    @app.post("/admin/toggle-registration")
    @master_required
    def toggle_registration():
        action = request.form.get("action", "off")
        value = "1" if action == "on" else "0"
        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO app_settings(key, value) VALUES('registration_enabled', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (value,),
            )
            conn.commit()
        return redirect(url_for("admin_panel"))

    @app.post("/admin/create-user")
    @master_required
    def create_user():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user").strip()
        if role not in {"user", "admin"} or not USERNAME_PATTERN.match(username) or len(password) < 8:
            flash("Неверные данные пользователя.", "error")
            return redirect(url_for("admin_panel"))
        try:
            with get_db_connection() as conn:
                conn.execute(
                    "INSERT INTO users(username, password_hash, role, status) VALUES(?, ?, ?, 'active')",
                    (username, generate_password_hash(password), role),
                )
                conn.commit()
            flash("Пользователь создан.", "success")
        except Exception:
            flash("Не удалось создать пользователя.", "error")
        return redirect(url_for("admin_panel"))

    @app.post("/admin/users/<int:user_id>/archive")
    @admin_or_master_required
    def archive_user(user_id: int):
        with get_db_connection() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not target or not _can_manage_actor(target, g.current_user):
                return redirect(url_for("admin_panel"))
            if target["role"] == "master" and count_master_accounts() <= 1:
                return redirect(url_for("admin_panel"))
            conn.execute("UPDATE users SET status = 'archived' WHERE id = ?", (user_id,))
            conn.execute(
                """
                UPDATE posts
                SET content_backup = CASE WHEN content_backup IS NULL OR content_backup = '' THEN content ELSE content_backup END,
                    content = 'placeholder post from deleted user',
                    author_state = 'archived'
                WHERE author_id = ?
                """,
                (user_id,),
            )
            conn.commit()
        return redirect(url_for("admin_panel"))

    @app.post("/admin/users/<int:user_id>/restore")
    @admin_or_master_required
    def restore_user(user_id: int):
        with get_db_connection() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not target or not _can_manage_actor(target, g.current_user):
                return redirect(url_for("admin_panel"))
            conn.execute("UPDATE users SET status='active' WHERE id = ?", (user_id,))
            conn.execute(
                """
                UPDATE posts
                SET content = CASE WHEN content_backup IS NOT NULL AND content_backup != '' THEN content_backup ELSE content END,
                    content_backup = NULL,
                    author_state = 'active'
                WHERE author_id = ?
                """,
                (user_id,),
            )
            conn.commit()
        return redirect(url_for("admin_panel"))

    @app.post("/admin/users/<int:user_id>/delete")
    @admin_or_master_required
    def delete_user(user_id: int):
        if g.current_user["role"] != "master" or user_id == g.current_user["id"]:
            return redirect(url_for("admin_panel"))
        with get_db_connection() as conn:
            target = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not target or target["role"] == "master":
                return redirect(url_for("admin_panel"))
            conn.execute(
                """
                UPDATE posts
                SET author_id = NULL,
                    author_name_snapshot = 'user deleted',
                    content = 'placeholder post from deleted user',
                    author_state = 'deleted'
                WHERE author_id = ?
                """,
                (user_id,),
            )
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
        return redirect(url_for("admin_panel"))
