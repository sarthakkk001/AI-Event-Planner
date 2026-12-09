import os
import pytest
from sqlalchemy import text

from app import create_app
from app.extensions import db
from config import Config, normalize_database_url


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = normalize_database_url(
        os.getenv(
            "TEST_DATABASE_URL",
            os.getenv("DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5433/agent_trio_test"),
        )
    )
    RATELIMIT_ENABLED = False
    AI_API_KEY = ""  # Deterministic engine by default in tests; LLM calls tested via monkeypatch


@pytest.fixture(scope="session")
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_tables(app):
    """Reset PostgreSQL tables between tests while preserving schema."""
    yield
    with app.app_context():
        db.session.remove()
        db.engine.dispose()
        table_names = [t.name for t in reversed(db.metadata.sorted_tables)]
        if table_names:
            joined = ", ".join(f'"{name}"' for name in table_names)
            with db.engine.begin() as conn:
                conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE;"))


@pytest.fixture()
def client(app):
    return app.test_client()
