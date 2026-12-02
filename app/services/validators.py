"""Shared exceptions and input validation helpers for backend services."""

from datetime import datetime
import re

from app.models import ALERT_STATUSES, SEVERITY_LEVELS, utc_now_naive

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ServiceError(Exception):
    """Domain error carrying an HTTP status code for clean API error handling."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def require_non_empty(value: str | None, field_label: str, max_length: int | None = None) -> str:
    """Ensure a required string field is non-empty after stripping whitespace."""
    cleaned = (value or "").strip()
    if not cleaned:
        raise ServiceError(f"{field_label} is required.", 400)
    if max_length and len(cleaned) > max_length:
        raise ServiceError(f"{field_label} must be at most {max_length} characters.", 400)
    return cleaned


def validate_email(email: str | None) -> str:
    """Normalize and validate an email address."""
    cleaned = require_non_empty(email, "Email", max_length=180).lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ServiceError("Please enter a valid email address.", 400)
    return cleaned


def validate_choice(value: str | None, allowed: tuple[str, ...], field_label: str) -> str:
    """Validate that a value belongs to an allowed set of options."""
    cleaned = require_non_empty(value, field_label)
    if cleaned not in allowed:
        raise ServiceError(
            f"Invalid {field_label}. Must be one of: {', '.join(allowed)}.", 400
        )
    return cleaned


def parse_datetime_input(raw_value: str | None, default_now: bool = False) -> datetime:
    """Parse HTML datetime-local or ISO-8601 strings into naive UTC-compatible datetime."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        if default_now:
            return utc_now_naive()
        raise ServiceError("Date and time is required.", 400)

    normalized = cleaned.replace("Z", "")
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(normalized, fmt)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(normalized)
        return parsed.replace(tzinfo=None)
    except ValueError as exc:
        raise ServiceError("Invalid date and time format.", 400) from exc


def validate_severity(value: str | None) -> str:
    """Validate disaster alert severity."""
    return validate_choice(value, SEVERITY_LEVELS, "Severity")


def validate_alert_status(value: str | None) -> str:
    """Validate disaster alert status."""
    return validate_choice(value, ALERT_STATUSES, "Alert status")
