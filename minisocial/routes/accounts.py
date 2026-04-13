import sqlite3

from flask import flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from minisocial.auth import login_required
from minisocial.config import USERNAME_PATTERN
from minisocial.db import get_db_connection


def is_registration_enabled() -> bool:
    with get_db_connection() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key='registration_enabled'").fetchone()
    return row is not None and row["value"] in {"1", "true", "on", "yes"}


def register_routes(app):
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "GET":
            return render_template("register.html", registration_enabled=is_registration_enabled())

        if not is_registration_enabled():
            flash("Регистрация отключена.", "error")
            return redirect(url_for("login"))

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not USERNAME_PATTERN.match(username):
            flash("Логин должен быть 3-32 символа: буквы, цифры или _.", "error")
            return redirect(url_for("register"))
        if len(password) < 8:
            flash("Пароль должен содержать минимум 8 символов.", "error")
            return redirect(url_for("register"))
        try:
            with get_db_connection() as conn:
                conn.execute(
                    "INSERT INTO users(username, password_hash, role, status) VALUES(?, ?, 'user', 'active')",
                    (username, generate_password_hash(password)),
                )
                conn.commit()
            flash("Регистрация выполнена. Теперь войдите.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Такой пользователь уже существует.", "error")
            return redirect(url_for("register"))
        except Exception:
            flash("Не удалось создать пользователя.", "error")
            return redirect(url_for("register"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db_connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Неверные учетные данные.", "error")
            return redirect(url_for("login"))
        if user["status"] != "active":
            session.clear()
            flash("Аккаунт архивирован.", "error")
            return redirect(url_for("login"))
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        flash("Вы вошли в систему.", "success")
        return redirect(url_for("feed_newest"))

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))
