from functools import wraps

from flask import flash, g, redirect, session, url_for

from .db import get_db_connection


def load_current_user() -> None:
    user_id = session.get("user_id")
    g.current_user = None
    if not user_id:
        return
    with get_db_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user or user["status"] != "active":
        session.clear()
        if user and user["status"] == "archived":
            flash("Аккаунт архивирован.", "error")
        return
    g.current_user = user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            flash("Сначала войдите в систему.", "error")
            return redirect(url_for("login"))
        with get_db_connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None:
            session.clear()
            flash("session no longer valid", "error")
            return redirect(url_for("login"))
        if user["status"] != "active":
            session.clear()
            flash("Аккаунт архивирован.", "error")
            return redirect(url_for("login"))
        session["username"] = user["username"]
        session["role"] = user["role"]
        g.current_user = user
        return view(*args, **kwargs)

    return wrapped


def admin_or_master_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.current_user["role"] not in {"admin", "master"}:
            flash("Недостаточно прав.", "error")
            return redirect(url_for("feed_newest"))
        return view(*args, **kwargs)

    return wrapped


def master_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.current_user["role"] != "master":
            flash("Требуются права master.", "error")
            return redirect(url_for("admin_panel"))
        return view(*args, **kwargs)

    return wrapped


def current_user_can_manage_post(post) -> bool:
    if not post:
        return False
    if g.get("current_user") is None:
        return False
    role = g.current_user["role"]
    return post["author_id"] == g.current_user["id"] or role in {"admin", "master"}
