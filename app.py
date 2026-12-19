"""Flask application factory."""

from flask import Flask

from config import Config
from db.connection import close_db, init_db
from routes.admin_portal import admin_bp
from routes.auth import auth_bp
from routes.provider_portal import provider_bp
from routes.webhooks import webhooks_bp
from routes.user_portal import user_bp


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.teardown_appcontext(close_db)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(provider_bp)
    app.register_blueprint(webhooks_bp)
    app.register_blueprint(user_bp)

    with app.app_context():
        init_db()

    return app


if __name__ == "__main__":
    create_app().run()
