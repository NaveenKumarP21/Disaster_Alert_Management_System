"""Authentication and user account business logic."""

from sqlalchemy import or_

from app.extensions import db
from app.models import User
from app.services.validators import ServiceError, require_non_empty, validate_email


def register_user(
    full_name: str | None,
    email: str | None,
    phone: str | None,
    password: str | None,
    confirm_password: str | None = None,
) -> User:
    """Register a new general user with a securely hashed password."""
    clean_name = require_non_empty(full_name, "Full name", max_length=120)
    clean_email = validate_email(email)
    clean_phone = (phone or "").strip()[:30] or None
    raw_password = password or ""

    if len(raw_password) < 6:
        raise ServiceError("Password must be at least 6 characters long.", 400)

    if confirm_password is not None and raw_password != confirm_password:
        raise ServiceError("Passwords do not match.", 400)

    existing = User.query.filter_by(email=clean_email).first()
    if existing:
        raise ServiceError("An account with this email already exists.", 409)

    user = User(
        full_name=clean_name,
        email=clean_email,
        phone=clean_phone,
        role="user",  # Never allow users to choose admin role during registration
        is_active=True,
    )
    user.set_password(raw_password)
    db.session.add(user)
    db.session.commit()
    return user


def _find_user_by_identifier(identifier: str | None) -> User | None:
    """Find a user by normalized email or username."""
    clean = (identifier or "").strip().lower()
    if not clean:
        return None
    return User.query.filter(or_(User.email == clean, User.username == clean)).first()


def authenticate_user(email: str | None, password: str | None) -> User:
    """Validate general user login credentials and ensure the account is active."""
    clean_email = validate_email(email)
    raw_password = password or ""
    if not raw_password:
        raise ServiceError("Password is required.", 400)

    user = User.query.filter_by(email=clean_email).first()
    if not user or not user.check_password(raw_password):
        raise ServiceError("Invalid email or password.", 401)

    if not user.is_active:
        raise ServiceError(
            "Your account has been deactivated. Please contact an administrator.", 403
        )

    return user


def authenticate_admin(identifier: str | None, password: str | None) -> User:
    """Verify administrator credentials (email or username) and enforce admin role."""
    clean_id = require_non_empty(identifier, "Admin email or username", max_length=180).lower()
    raw_password = password or ""
    if not raw_password:
        raise ServiceError("Password is required.", 400)

    user = _find_user_by_identifier(clean_id)
    if not user or not user.check_password(raw_password):
        raise ServiceError("Invalid administrator credentials.", 401)

    if user.role != "admin":
        raise ServiceError("Invalid administrator credentials.", 403)

    if not user.is_active:
        raise ServiceError(
            "This administrator account is currently deactivated.", 403
        )

    return user


def update_user_profile(
    user_id: int,
    full_name: str | None,
    phone: str | None = None,
    current_password: str | None = None,
    new_password: str | None = None,
) -> User:
    """Update a user's profile details and optionally change password."""
    user = db.session.get(User, user_id)
    if not user:
        raise ServiceError("User account not found.", 404)

    user.full_name = require_non_empty(full_name, "Full name", max_length=120)
    user.phone = (phone or "").strip()[:30] or None

    if new_password:
        if not current_password or not user.check_password(current_password):
            raise ServiceError("Current password is incorrect.", 400)
        if len(new_password) < 6:
            raise ServiceError("New password must be at least 6 characters long.", 400)
        user.set_password(new_password)

    db.session.commit()
    return user
