"""Flask application factory for the Disaster Alert and Management System."""

import os
from pathlib import Path
import secrets

import click
from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    send_from_directory,
    session,
)
from werkzeug.exceptions import RequestEntityTooLarge

from app.extensions import cors, db, migrate
from app.models import User
from app.routes import register_blueprints
from app.routes.decorators import get_current_user
from app.services.seed_service import ensure_demo_users, seed_reference_data
from config import Config

CSRF_EXEMPT_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


def get_csrf_token() -> str:
    """Get or generate a per-session CSRF token."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def create_app(config_class: type[Config] = Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}},
        supports_credentials=True,
    )

    register_blueprints(app)

    @app.before_request
    def verify_csrf_token():
        """Enforce CSRF token verification on state-changing requests."""
        if not app.config.get("WTF_CSRF_ENABLED", True):
            return None
        if request.method in CSRF_EXEMPT_METHODS:
            return None

        session_token = session.get("csrf_token")
        request_token = (
            request.headers.get("X-CSRFToken")
            or request.headers.get("X-CSRF-Token")
            or request.form.get("csrf_token")
        )
        if not request_token and request.is_json:
            body = request.get_json(silent=True)
            if isinstance(body, dict):
                request_token = body.get("csrf_token")

        if (
            not session_token
            or not request_token
            or not secrets.compare_digest(str(session_token), str(request_token))
        ):
            if request.path.startswith("/api/"):
                return (
                    jsonify(
                        {"error": "Invalid or missing CSRF token. Please refresh and try again."}
                    ),
                    403,
                )
            return (
                render_template(
                    "error.html",
                    code=403,
                    title="Security Verification Failed",
                    message="Your session security token is missing or expired. Please go back, refresh the page, and try again.",
                ),
                403,
            )
        return None

    @app.get("/uploads/<path:filename>")
    def serve_uploaded_file(filename: str):
        """Serve uploaded disaster report images safely from UPLOAD_FOLDER."""
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.context_processor
    def inject_template_globals():
        return {
            "current_user": get_current_user(),
            "csrf_token": get_csrf_token(),
        }

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested API endpoint was not found."}), 404
        return (
            render_template(
                "error.html",
                code=404,
                title="Page Not Found",
                message="The page you requested does not exist.",
            ),
            404,
        )

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(error):
        max_mb = os.environ.get("MAX_UPLOAD_SIZE_MB", "5")
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {"error": f"Uploaded file is too large. Maximum allowed size is {max_mb} MB."}
                ),
                413,
            )
        return (
            render_template(
                "error.html",
                code=413,
                title="File Too Large",
                message=f"Uploaded file exceeds the {max_mb} MB limit.",
            ),
            413,
        )

    @app.errorhandler(500)
    def handle_server_error(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected internal server error occurred."}), 500
        return (
            render_template(
                "error.html",
                code=500,
                title="Server Error",
                message="Something went wrong on our side. Please try again shortly.",
            ),
            500,
        )

    _register_cli_commands(app)
    return app


def _register_cli_commands(app: Flask) -> None:
    """Register beginner-friendly Flask CLI commands for setup and admin creation."""

    @app.cli.command("init-db")
    def init_db_command():
        """Create database tables and seed initial demonstration data."""
        db.create_all()
        counts = seed_reference_data()
        user_flags = ensure_demo_users()
        click.echo(
            f"Database initialized. Seeded contacts={counts['contacts']}, "
            f"guidelines={counts['guidelines']}, alerts={counts['alerts']}, "
            f"demo_admin_created={user_flags['admin']}, demo_user_created={user_flags['demo_user']}."
        )

    @app.cli.command("seed-db")
    @click.option("--with-demo-users/--no-demo-users", default=True)
    def seed_db_command(with_demo_users: bool):
        """Seed sample alerts, contacts, guidelines, and optional demo accounts."""
        counts = seed_reference_data()
        click.echo(
            f"Seeded contacts={counts['contacts']}, guidelines={counts['guidelines']}, "
            f"alerts={counts['alerts']}."
        )
        if with_demo_users:
            user_flags = ensure_demo_users()
            click.echo(
                f"Demo accounts checked (admin_created={user_flags['admin']}, "
                f"demo_user_created={user_flags['demo_user']})."
            )

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Administrator Full Name")
    @click.option("--email", prompt="Administrator Email")
    @click.option("--username", default="", prompt="Administrator Username (optional)")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin_command(name: str, email: str, username: str, password: str):
        """Create a new administrator account or promote an existing user."""
        clean_email = email.strip().lower()
        clean_username = username.strip().lower() or None
        if len(password) < 6:
            raise click.ClickException("Password must be at least 6 characters long.")

        user = User.query.filter_by(email=clean_email).first()
        if user:
            user.full_name = name.strip()
            if clean_username:
                user.username = clean_username
            user.role = "admin"
            user.is_active = True
            user.set_password(password)
            db.session.commit()
            click.echo(f"Updated existing account '{clean_email}' to Administrator.")
        else:
            user = User(
                full_name=name.strip(),
                username=clean_username,
                email=clean_email,
                role="admin",
                is_active=True,
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            click.echo(f"Created new Administrator account '{clean_email}'.")
