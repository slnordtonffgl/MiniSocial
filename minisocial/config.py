import os
import re
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

IS_PRODUCTION = os.getenv("FLASK_ENV", "development").lower() == "production"

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,32}$")
MAX_POST_CONTENT_LENGTH = 280
MAX_POST_IMAGE_BYTES = 300 * 1024
MAX_IMAGES_PER_POST = 4
MAX_IMAGE_URL_LENGTH = 1024
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
PIXEL_ART_SIZE = 8
MAX_AVATAR_BYTES = 64 * 1024
AVATAR_MIME = "image/png"
TRENDING_LIKE_WEIGHT = 3.0
TRENDING_DECAY_PER_HOUR = 0.25


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "minisocial.db"))
REGISTRATION_ENABLED_DEFAULT = _as_bool(os.getenv("REGISTRATION_ENABLED_DEFAULT"), True)
MASTER_ADMIN_USERNAME = os.getenv("MASTER_ADMIN_USERNAME", "admin")
MASTER_ADMIN_PASSWORD = os.getenv("MASTER_ADMIN_PASSWORD", "admin12345")
MINISOCIAL_SKIP_AUTO_DEMO_SEED = _as_bool(os.getenv("MINISOCIAL_SKIP_AUTO_DEMO_SEED"), False)


def build_flask_config() -> dict:
    secret_key = os.getenv("FLASK_SECRET_KEY", "dev-only-fixed-secret-key")
    if IS_PRODUCTION and secret_key == "dev-only-fixed-secret-key":
        raise RuntimeError("FLASK_SECRET_KEY is required in production")
    if IS_PRODUCTION and (not os.getenv("MASTER_ADMIN_USERNAME") or not os.getenv("MASTER_ADMIN_PASSWORD")):
        raise RuntimeError("MASTER_ADMIN_USERNAME and MASTER_ADMIN_PASSWORD are required in production")
    return {
        "SECRET_KEY": secret_key,
        "DATABASE_PATH": DATABASE_PATH,
        "MAX_CONTENT_LENGTH": 5 * 1024 * 1024,
    }
