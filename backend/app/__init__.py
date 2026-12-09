from flask import Flask
from config import Config
from app.extensions import cors, db, jwt, limiter, migrate
from app.routes import register_blueprints
from app.utils.errors import register_error_handlers


def create_app(config_object=Config) -> Flask:
    flask_app = Flask(__name__)
    flask_app.config.from_object(config_object)

    db.init_app(flask_app)
    migrate.init_app(flask_app, db)
    jwt.init_app(flask_app)
    limiter.init_app(flask_app)

    cors.init_app(
        flask_app,
        resources={
            r"/api/*": {
                "origins": flask_app.config.get("FRONTEND_URLS", ["*"]),
                "allow_headers": ["Content-Type", "Authorization", "X-Organization-Id"],
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            }
        },
        supports_credentials=True,
    )

    # Import models so Alembic/Flask-Migrate discovers all tables
    import app.models  # noqa: F401

    register_blueprints(flask_app)
    register_error_handlers(flask_app)

    @flask_app.cli.command("seed-demo")
    def seed_demo_command():
        """Seed optional realistic demonstration organization and events."""
        from app.services.seed_service import seed_demo_data

        seeded = seed_demo_data()
        print("Demo data seeded." if seeded else "Database already populated; skipped seeding.")

    return flask_app
