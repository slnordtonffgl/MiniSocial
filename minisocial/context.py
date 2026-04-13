from flask import g

from .config import MAX_IMAGES_PER_POST, MAX_POST_CONTENT_LENGTH


def build_template_context() -> dict:
    current_user = g.get("current_user")
    return {
        "MAX_POST_CONTENT_LENGTH": MAX_POST_CONTENT_LENGTH,
        "MAX_IMAGES_PER_POST": MAX_IMAGES_PER_POST,
        "current_user": current_user,
    }
