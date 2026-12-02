"""Route helpers and role-based access control decorators."""

from functools import wraps
from typing import Callable

from flask import has_request_context, jsonify, redirect, render_template, request, session, url_for

from app.extensions import db
from app.models import User
from app.services.validators import ServiceError


def get_current_user() -> User | None:
    """Resolve the currently authenticated active user from the session."""
    if not has_request_context():
        return None

    if hasattr(request, "_cached_current_user"):
        return request._cached_current_user

    user_id = session.get("user_id")
    if not user_id:
        request._cached_current_user = None
        return None

    user = db.session.get(User, user_id)
    if not user or not user.is_active:
        session.clear()
        request._cached_current_user = None
        return None

    request._cached_current_user = user
    return user


def api_login_required(func: Callable):
    """Require an authenticated user for JSON API endpoints."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return func(*args, **kwargs)

    return wrapper


def api_admin_required(func: Callable):
    """Require an authenticated administrator for JSON API endpoints."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        if user.role != "admin":
            return jsonify({"error": "Administrator privileges required."}), 403
        return func(*args, **kwargs)

    return wrapper


def page_login_required(func: Callable):
    """Require an authenticated user for HTML pages."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return redirect(url_for("pages.login_page", next=request.path))
        return func(*args, **kwargs)

    return wrapper


def page_admin_required(func: Callable):
    """Require an administrator for Admin Panel HTML pages."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user or user.role != "admin":
            return redirect(url_for("pages.admin_login_page", next=request.path))
        return func(*args, **kwargs)

    return wrapper


def handle_api_errors(func: Callable):
    """Translate ServiceError exceptions into clean JSON responses."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ServiceError as err:
            return jsonify({"error": err.message}), err.status_code

    return wrapper
