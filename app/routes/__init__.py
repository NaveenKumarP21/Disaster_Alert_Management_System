"""Blueprint registration and health check route."""

from flask import Flask, jsonify
from sqlalchemy import text

from app.extensions import db
from app.routes.admin import admin_bp
from app.routes.alerts import alerts_bp
from app.routes.auth import auth_bp
from app.routes.contacts import contacts_bp
from app.routes.guidelines import guidelines_bp
from app.routes.pages import pages_bp
from app.routes.reports import reports_bp


def register_blueprints(app: Flask) -> None:
    """Attach all API and page blueprints to the Flask application."""
    app.register_blueprint(pages_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(contacts_bp)
    app.register_blueprint(guidelines_bp)
    app.register_blueprint(admin_bp)

    @app.get("/api/health")
    def api_health():
        """Health check endpoint verifying app and MySQL database connectivity."""
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "healthy", "database": "connected"}), 200
        except Exception as exc:
            return (
                jsonify(
                    {
                        "status": "unhealthy",
                        "database": "disconnected",
                        "error": str(exc),
                    }
                ),
                503,
            )
