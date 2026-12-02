"""Disaster alert CRUD, search, filtering, and sorting logic."""

from typing import Any

from sqlalchemy import case, or_

from app.extensions import db
from app.models import DisasterAlert
from app.services.validators import (
    ServiceError,
    parse_datetime_input,
    require_non_empty,
    validate_alert_status,
    validate_severity,
)


def list_alerts(
    search: str | None = None,
    disaster_type: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    active_only: bool = False,
    published_only: bool = False,
    sort: str = "latest",
) -> list[DisasterAlert]:
    """Query disaster alerts with optional search, filters, and sorting."""
    query = DisasterAlert.query

    if published_only:
        query = query.filter(DisasterAlert.is_published.is_(True))

    if active_only:
        query = query.filter(DisasterAlert.is_active.is_(True))

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                DisasterAlert.title.ilike(term),
                DisasterAlert.location.ilike(term),
                DisasterAlert.disaster_type.ilike(term),
            )
        )

    if disaster_type and disaster_type.strip() and disaster_type.lower() != "all":
        query = query.filter(DisasterAlert.disaster_type == disaster_type.strip())

    if severity and severity.strip() and severity.lower() != "all":
        query = query.filter(DisasterAlert.severity == severity.strip())

    if status and status.strip() and status.lower() != "all":
        query = query.filter(DisasterAlert.status == status.strip())

    if sort == "severity":
        severity_rank = case(
            (DisasterAlert.severity == "Critical", 1),
            (DisasterAlert.severity == "High", 2),
            (DisasterAlert.severity == "Moderate", 3),
            else_=4,
        )
        query = query.order_by(severity_rank.asc(), DisasterAlert.occurred_at.desc())
    elif sort == "oldest":
        query = query.order_by(DisasterAlert.occurred_at.asc(), DisasterAlert.id.asc())
    else:
        query = query.order_by(DisasterAlert.occurred_at.desc(), DisasterAlert.id.desc())

    return query.all()


def get_alert_or_404(alert_id: int, published_only: bool = False) -> DisasterAlert:
    """Fetch a single disaster alert or raise 404 ServiceError."""
    alert = db.session.get(DisasterAlert, alert_id)
    if not alert or (published_only and not alert.is_published):
        raise ServiceError("Disaster alert not found.", 404)
    return alert


def create_alert(payload: dict[str, Any], created_by_id: int | None) -> DisasterAlert:
    """Validate input and persist a new disaster alert."""
    title = require_non_empty(payload.get("title"), "Alert title", max_length=200)
    disaster_type = require_non_empty(
        payload.get("disaster_type"), "Disaster type", max_length=80
    )
    location = require_non_empty(payload.get("location"), "Affected location", max_length=200)
    severity = validate_severity(payload.get("severity", "Moderate"))
    description = require_non_empty(payload.get("description"), "Alert description")
    safety_instructions = require_non_empty(
        payload.get("safety_instructions"), "Safety instructions"
    )
    status = validate_alert_status(payload.get("status", "Active"))
    occurred_at = parse_datetime_input(payload.get("occurred_at"), default_now=True)

    is_active_raw = payload.get("is_active")
    if is_active_raw is None:
        is_active = status in ("Active", "Monitoring")
    else:
        is_active = bool(is_active_raw)

    is_published_raw = payload.get("is_published")
    is_published = True if is_published_raw is None else bool(is_published_raw)

    alert = DisasterAlert(
        title=title,
        disaster_type=disaster_type,
        location=location,
        severity=severity,
        description=description,
        safety_instructions=safety_instructions,
        status=status,
        is_active=is_active,
        is_published=is_published,
        occurred_at=occurred_at,
        created_by=created_by_id,
    )
    db.session.add(alert)
    db.session.commit()
    return alert


def update_alert(alert_id: int, payload: dict[str, Any]) -> DisasterAlert:
    """Update an existing disaster alert with validated fields."""
    alert = get_alert_or_404(alert_id)

    if "title" in payload:
        alert.title = require_non_empty(payload.get("title"), "Alert title", max_length=200)
    if "disaster_type" in payload:
        alert.disaster_type = require_non_empty(
            payload.get("disaster_type"), "Disaster type", max_length=80
        )
    if "location" in payload:
        alert.location = require_non_empty(
            payload.get("location"), "Affected location", max_length=200
        )
    if "severity" in payload:
        alert.severity = validate_severity(payload.get("severity"))
    if "description" in payload:
        alert.description = require_non_empty(
            payload.get("description"), "Alert description"
        )
    if "safety_instructions" in payload:
        alert.safety_instructions = require_non_empty(
            payload.get("safety_instructions"), "Safety instructions"
        )
    if "status" in payload:
        alert.status = validate_alert_status(payload.get("status"))
        if "is_active" not in payload:
            alert.is_active = alert.status in ("Active", "Monitoring")
    if "is_active" in payload:
        alert.is_active = bool(payload.get("is_active"))
        if not alert.is_active and alert.status == "Active" and "status" not in payload:
            alert.status = "Inactive"
        elif alert.is_active and alert.status == "Inactive" and "status" not in payload:
            alert.status = "Active"
    if "is_published" in payload:
        alert.is_published = bool(payload.get("is_published"))
    if "occurred_at" in payload and payload.get("occurred_at"):
        alert.occurred_at = parse_datetime_input(payload.get("occurred_at"))

    db.session.commit()
    return alert


def delete_alert(alert_id: int) -> None:
    """Delete a disaster alert from the database."""
    alert = get_alert_or_404(alert_id)
    db.session.delete(alert)
    db.session.commit()
