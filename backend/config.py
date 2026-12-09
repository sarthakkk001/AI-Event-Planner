import importlib.util
import os
import sys
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _detect_pg_scheme() -> str:
    """Choose the best available PostgreSQL SQLAlchemy dialect."""
    if importlib.util.find_spec("psycopg2") is not None:
        return "postgresql+psycopg2://"
    if sys.version_info >= (3, 14) and importlib.util.find_spec("pg8000") is not None:
        return "postgresql+pg8000://"
    if importlib.util.find_spec("psycopg") is not None:
        return "postgresql+psycopg://"
    if importlib.util.find_spec("pg8000") is not None:
        return "postgresql+pg8000://"
    return "postgresql://"


def normalize_database_url(raw_url: str | None) -> str:
    """Normalize Render/Heroku-style postgres:// URLs and select an available driver."""
    if not raw_url:
        raw_url = "postgresql://postgres:postgres@localhost:5432/agent_trio_db"

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]

    # If caller specified bare postgresql://, attach the available driver dialect
    if url.startswith("postgresql://"):
        url = _detect_pg_scheme() + url[len("postgresql://") :]

    return url


def parse_cors_origins(raw_origins: str | None) -> list[str]:
    if not raw_origins:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    return [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]


class Config:
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = FLASK_ENV == "development"
    TESTING = False

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-in-production-32chars")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "480"))
    )
    JWT_TOKEN_LOCATION = ["headers"]

    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    FRONTEND_URLS = parse_cors_origins(os.getenv("FRONTEND_URL"))

    # AI Configuration (server-side only)
    AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").lower()
    AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
    AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
    AI_BASE_URL = os.getenv("AI_BASE_URL", "").strip()
    AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "45"))
    AI_MAX_REVIEW_ITERATIONS = int(os.getenv("AI_MAX_REVIEW_ITERATIONS", "3"))

    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    ENABLE_DEMO_SEED = os.getenv("ENABLE_DEMO_SEED", "true").lower() == "true"
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB request cap
