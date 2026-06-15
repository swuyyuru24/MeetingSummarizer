import os

from flask import Flask

from app.config import settings


def create_app() -> Flask:
    """Application factory for the MeetingSummarizer web app."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["MAX_CONTENT_LENGTH"] = settings.max_upload_mb * 1024 * 1024

    os.makedirs(settings.upload_dir, exist_ok=True)

    # Create tables on startup (simple bootstrap; swap for Alembic in prod).
    from app.database import init_db

    init_db()

    from app.routes import bp

    app.register_blueprint(bp)

    return app
