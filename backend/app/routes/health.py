from flask import Blueprint, jsonify
from sqlalchemy import text
from app.extensions import db

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        return jsonify({"status": "unhealthy", "database": "disconnected"}), 503

    return jsonify({"status": "healthy", "database": db_status, "service": "agent-trio-api"}), 200
