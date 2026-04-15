from pathlib import Path

from flask import Flask

from .auth import load_current_user
from .config import MINISOCIAL_SKIP_AUTO_DEMO_SEED, build_flask_config
from .context import build_template_context
from .db import init_db
from .routes import register_all_routes

__all__ = ["create_app"]


def _build_flask_app() -> Flask:
    project_root = Path(__file__).resolve().parent.parent
    return Flask(
        __name__,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "static"),
    )


def _register_context_hooks(app: Flask) -> None:
    @app.before_request
    def _load_current_user() -> None:
        load_current_user()

    @app.context_processor
    def _context_processor() -> dict:
        return build_template_context()


def _initialize_database(app: Flask) -> None:
    with app.app_context():
        init_db()
        if not MINISOCIAL_SKIP_AUTO_DEMO_SEED:
            try:
                from seed_demo import run_demo_seed

                run_demo_seed(auto=True)
            except Exception:
                pass


def create_app() -> Flask:
    """Application factory: build app, wire contexts/routes, initialize DB."""
    app = _build_flask_app()
    app.config.update(build_flask_config())
    _register_context_hooks(app)
    register_all_routes(app)
    _initialize_database(app)
    return app
