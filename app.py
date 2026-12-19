"""Compatibility entry point for WSGI hosts and local development."""

from backend.app import app, create_app

if __name__ == "__main__":
    from backend.config import Config

    app.run(host="0.0.0.0", port=Config.PORT)
