from collections.abc import Callable

from flask import Flask

from .accounts import register_routes as register_account_routes
from .admin import register_routes as register_admin_routes
from .feed import register_routes as register_feed_routes
from .media import register_routes as register_media_routes
from .posts import register_routes as register_post_routes

RouteRegistrar = Callable[[Flask], None]

ROUTE_REGISTRARS: tuple[RouteRegistrar, ...] = (
    register_feed_routes,
    register_account_routes,
    register_post_routes,
    register_media_routes,
    register_admin_routes,
)


def register_all_routes(app: Flask) -> None:
    for registrar in ROUTE_REGISTRARS:
        registrar(app)

