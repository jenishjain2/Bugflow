import os
from datetime import timedelta

class ProductionConfig:
    """
    Production Deployment Configuration for BugFlow (Milestone 4 Day 6).
    Configured for enterprise deployment with PostgreSQL / SQLite.
    """
    DEBUG = False
    TESTING = False

    # Production Secret Keys (override with environment variables)
    SECRET_KEY = os.environ.get("SECRET_KEY", "prod-bugflow-enterprise-secret-key-xyz987")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "prod-jwt-secure-signing-key-456")
    JWT_EXPIRATION_SECONDS = int(os.environ.get("JWT_EXPIRATION_SECONDS", 86400))  # 24 hours

    # Database Configuration (PostgreSQL supported, fallback to production SQLite)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), 'bugflow.db'))}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # Uploads directory
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(BASE_DIR, "uploads"))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max

    # Security Cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    PORT = int(os.environ.get("PORT", 8080))
