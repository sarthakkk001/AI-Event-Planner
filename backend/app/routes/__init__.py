from app.routes.ai import ai_bp
from app.routes.auth import auth_bp
from app.routes.budget import budget_bp
from app.routes.dashboard import dashboard_bp
from app.routes.events import events_bp
from app.routes.health import health_bp
from app.routes.organizations import orgs_bp
from app.routes.tasks import tasks_bp
from app.routes.volunteers import volunteers_bp


def register_blueprints(app):
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(orgs_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(volunteers_bp)
