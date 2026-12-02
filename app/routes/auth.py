"""Authentication and user profile REST API endpoints."""

from flask import Blueprint, jsonify, request, session

from app.routes.decorators import api_login_required, get_current_user, handle_api_errors
from app.services.admin_service import log_admin_action
from app.services.auth_service import (
    authenticate_admin,
    authenticate_user,
    register_user,
    update_user_profile,
)

auth_bp = Blueprint("auth_api", __name__, url_prefix="/api/auth")


def _establish_session(user) -> None:
    """Start a clean session for an authenticated user while preserving CSRF token."""
    csrf_token = session.get("csrf_token")
    session.clear()
    if csrf_token:
        session["csrf_token"] = csrf_token
    session.permanent = True
    session["user_id"] = user.id
    session["user_role"] = user.role


@auth_bp.post("/register")
@handle_api_errors
def api_register():
    """Register a new general user and start an authenticated session."""
    data = request.get_json(silent=True) or {}
    user = register_user(
        full_name=data.get("full_name"),
        email=data.get("email"),
        phone=data.get("phone"),
        password=data.get("password"),
        confirm_password=data.get("confirm_password"),
    )
    _establish_session(user)
    return (
        jsonify(
            {
                "message": "Registration successful. Welcome to AegisAlert.",
                "user": user.to_dict(),
            }
        ),
        201,
    )


@auth_bp.post("/login")
@handle_api_errors
def api_login():
    """Authenticate a user and create a session."""
    data = request.get_json(silent=True) or {}
    user = authenticate_user(
        email=data.get("email"),
        password=data.get("password"),
    )
    _establish_session(user)
    return (
        jsonify(
            {
                "message": f"Signed in as {user.full_name}.",
                "user": user.to_dict(),
            }
        ),
        200,
    )


@auth_bp.post("/admin-login")
@handle_api_errors
def api_admin_login():
    """Authenticate an administrator specifically for the Admin Panel."""
    data = request.get_json(silent=True) or {}
    identifier = data.get("identifier") or data.get("email") or data.get("username")
    admin_user = authenticate_admin(
        identifier=identifier,
        password=data.get("password"),
    )
    _establish_session(admin_user)
    log_admin_action(
        admin_id=admin_user.id,
        action="Admin Login",
        target_type="User",
        target_id=admin_user.id,
        details=f"Administrator {admin_user.email} signed in to the Admin Panel.",
    )
    return (
        jsonify(
            {
                "message": f"Administrator access granted for {admin_user.full_name}.",
                "user": admin_user.to_dict(),
            }
        ),
        200,
    )


@auth_bp.post("/logout")
def api_logout():
    """Clear the current user session."""
    session.clear()
    return jsonify({"message": "You have been logged out successfully."}), 200


@auth_bp.get("/me")
def api_me():
    """Return the currently authenticated user profile or null."""
    user = get_current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify({"authenticated": True, "user": user.to_dict(include_stats=True)}), 200


@auth_bp.get("/profile")
@api_login_required
@handle_api_errors
def api_get_profile():
    """Return full profile of the logged-in user."""
    user = get_current_user()
    return jsonify({"user": user.to_dict(include_stats=True)}), 200


@auth_bp.put("/profile")
@api_login_required
@handle_api_errors
def api_update_profile():
    """Update the logged-in user's profile information or password."""
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    updated = update_user_profile(
        user_id=user.id,
        full_name=data.get("full_name"),
        phone=data.get("phone"),
        current_password=data.get("current_password"),
        new_password=data.get("new_password"),
    )
    return (
        jsonify(
            {
                "message": "Profile updated successfully.",
                "user": updated.to_dict(include_stats=True),
            }
        ),
        200,
    )
