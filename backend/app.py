"""Flask application factory."""

from pathlib import Path

from flask import Flask, redirect, url_for

from .config import Config
from .db.connection import close_db, init_db
from .routes.admin_portal import admin_bp, verify_provider
from .routes.auth import auth_bp, login as auth_login, logout as auth_logout
from .routes.auth import register_provider as auth_register_provider
from .routes.auth import register_user as auth_register_user
from .routes.provider_portal import provider_bp
from .routes.webhooks import webhooks_bp
from .routes.user_portal import user_bp


def create_app(config_object=Config):
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    app = Flask(
        __name__,
        template_folder=str(frontend_dir / "templates"),
        static_folder=str(frontend_dir / "static"),
    )
    app.config.from_object(config_object)
    app.teardown_appcontext(close_db)
    app.register_blueprint(auth_bp)
    app.add_url_rule("/login", endpoint="user_login", view_func=auth_login, methods=["GET", "POST"])
    app.add_url_rule("/register/user", endpoint="user_register", view_func=auth_register_user, methods=["GET", "POST"])
    app.add_url_rule("/register/provider", endpoint="provider_register", view_func=auth_register_provider, methods=["GET", "POST"])
    app.add_url_rule("/logout", endpoint="account_logout", view_func=auth_logout, methods=["POST"])
    app.register_blueprint(admin_bp)
    app.add_url_rule(
        "/api/providers/<int:provider_id>/verify",
        endpoint="admin_verify_provider",
        view_func=verify_provider,
        methods=["POST"],
    )
    app.register_blueprint(provider_bp)
    app.register_blueprint(webhooks_bp)
    app.register_blueprint(user_bp)

    @app.get("/")
    def home():
        return redirect(url_for("user_portal.portal"))

    with app.app_context():
        init_db()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT)
