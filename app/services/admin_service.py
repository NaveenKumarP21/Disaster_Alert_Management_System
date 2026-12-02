"""Administrator analytics, activity logs, user management, contacts, and guidelines services."""

import json
from typing import Any

from sqlalchemy import func, or_

from app.extensions import db
from app.models import (
    SEVERITY_LEVELS,
    AdminActivityLog,
    DisasterAlert,
    DisasterReport,
    EmergencyContact,
    SafetyGuideline,
    User,
)
from app.services.validators import ServiceError, require_non_empty


def log_admin_action(
    admin_id: int | None,
    action: str,
    target_type: str,
    target_id: int | None,
    details: str,
) -> AdminActivityLog:
    """Persist an administrative audit log entry."""
    entry = AdminActivityLog(
        admin_id=admin_id,
        action=action[:100],
        target_type=target_type[:60],
        target_id=target_id,
        details=details[:255],
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def get_overview_metrics() -> dict[str, Any]:
    """Compute database-backed overview counts, charts, and recent activity for admin."""
    total_alerts = DisasterAlert.query.count()
    active_alerts = DisasterAlert.query.filter(
        DisasterAlert.is_active.is_(True),
        DisasterAlert.status.in_(("Active", "Monitoring")),
    ).count()

    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()

    pending_reports = DisasterReport.query.filter_by(status="Pending").count()
    approved_reports = DisasterReport.query.filter_by(status="Approved").count()
    rejected_reports = DisasterReport.query.filter_by(status="Rejected").count()
    total_reports = pending_reports + approved_reports + rejected_reports

    total_contacts = EmergencyContact.query.count()
    total_guidelines = SafetyGuideline.query.count()

    severity_rows = (
        db.session.query(DisasterAlert.severity, func.count(DisasterAlert.id))
        .group_by(DisasterAlert.severity)
        .all()
    )
    alerts_by_severity = {level: 0 for level in SEVERITY_LEVELS}
    for sev, count in severity_rows:
        alerts_by_severity[sev] = count

    type_rows = (
        db.session.query(DisasterAlert.disaster_type, func.count(DisasterAlert.id))
        .group_by(DisasterAlert.disaster_type)
        .order_by(func.count(DisasterAlert.id).desc())
        .all()
    )
    alerts_by_type = {dtype: count for dtype, count in type_rows}

    recent_reports = (
        DisasterReport.query.order_by(
            DisasterReport.created_at.desc(), DisasterReport.id.desc()
        )
        .limit(5)
        .all()
    )
    recent_activity = (
        AdminActivityLog.query.order_by(
            AdminActivityLog.created_at.desc(), AdminActivityLog.id.desc()
        )
        .limit(10)
        .all()
    )

    return {
        "counts": {
            "total_alerts": total_alerts,
            "active_alerts": active_alerts,
            "total_users": total_users,
            "active_users": active_users,
            "total_reports": total_reports,
            "pending_reports": pending_reports,
            "approved_reports": approved_reports,
            "rejected_reports": rejected_reports,
            "total_contacts": total_contacts,
            "total_guidelines": total_guidelines,
        },
        "charts": {
            "alerts_by_severity": alerts_by_severity,
            "alerts_by_type": alerts_by_type,
            "reports_by_status": {
                "Pending": pending_reports,
                "Approved": approved_reports,
                "Rejected": rejected_reports,
            },
        },
        "recent_reports": [r.to_dict() for r in recent_reports],
        "recent_activity": [a.to_dict() for a in recent_activity],
    }


def list_users(
    search: str | None = None,
    role: str | None = None,
    status: str | None = None,
) -> list[User]:
    """List registered users with optional search, role, and active status filter."""
    query = User.query

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(term),
                User.email.ilike(term),
                User.username.ilike(term),
            )
        )
    if role and role.lower() != "all":
        query = query.filter(User.role == role)
    if status and status.lower() != "all":
        if status.lower() == "active":
            query = query.filter(User.is_active.is_(True))
        elif status.lower() == "inactive":
            query = query.filter(User.is_active.is_(False))

    return query.order_by(User.created_at.desc(), User.id.desc()).all()


def get_user_detail(user_id: int) -> dict[str, Any]:
    """Return full user details and their recent submitted reports."""
    user = db.session.get(User, user_id)
    if not user:
        raise ServiceError("User not found.", 404)

    data = user.to_dict(include_stats=True)
    recent_reports = (
        DisasterReport.query.filter_by(user_id=user.id)
        .order_by(DisasterReport.created_at.desc())
        .limit(10)
        .all()
    )
    data["recent_reports"] = [r.to_dict(include_reporter=False) for r in recent_reports]
    return data


def set_user_active_status(
    target_user_id: int,
    is_active: bool,
    acting_admin_id: int,
) -> User:
    """Activate or deactivate a user account while preventing admin lockout."""
    user = db.session.get(User, target_user_id)
    if not user:
        raise ServiceError("User not found.", 404)

    if user.id == acting_admin_id and not is_active:
        raise ServiceError("You cannot deactivate your own administrator account.", 400)

    if user.role == "admin" and not is_active:
        other_active_admins = User.query.filter(
            User.role == "admin",
            User.is_active.is_(True),
            User.id != user.id,
        ).count()
        if other_active_admins == 0:
            raise ServiceError(
                "Cannot deactivate the last remaining active administrator.", 400
            )

    user.is_active = bool(is_active)
    db.session.commit()
    return user


# =============================================================================
# EMERGENCY CONTACT MANAGEMENT
# =============================================================================


def list_all_contacts() -> list[EmergencyContact]:
    """Return all emergency contacts for admin management."""
    return EmergencyContact.query.order_by(
        EmergencyContact.is_primary.desc(),
        EmergencyContact.display_order.asc(),
        EmergencyContact.id.asc(),
    ).all()


def create_contact(payload: dict[str, Any]) -> EmergencyContact:
    """Create a new emergency contact record."""
    name = require_non_empty(payload.get("name"), "Contact name", max_length=150)
    category = require_non_empty(payload.get("category"), "Category", max_length=80)
    phone_number = require_non_empty(
        payload.get("phone_number"), "Phone number", max_length=40
    )
    description = require_non_empty(payload.get("description"), "Description")
    region = (payload.get("region") or "Verify for deployment location").strip()[:120]
    is_primary = bool(payload.get("is_primary", False))
    try:
        display_order = int(payload.get("display_order", 0) or 0)
    except (TypeError, ValueError) as exc:
        raise ServiceError("Display order must be a valid integer.", 400) from exc

    contact = EmergencyContact(
        name=name,
        category=category,
        phone_number=phone_number,
        description=description,
        region=region,
        is_primary=is_primary,
        display_order=display_order,
    )
    db.session.add(contact)
    db.session.commit()
    return contact


def update_contact(contact_id: int, payload: dict[str, Any]) -> EmergencyContact:
    """Update an existing emergency contact record."""
    contact = db.session.get(EmergencyContact, contact_id)
    if not contact:
        raise ServiceError("Emergency contact not found.", 404)

    if "name" in payload:
        contact.name = require_non_empty(payload.get("name"), "Contact name", max_length=150)
    if "category" in payload:
        contact.category = require_non_empty(payload.get("category"), "Category", max_length=80)
    if "phone_number" in payload:
        contact.phone_number = require_non_empty(
            payload.get("phone_number"), "Phone number", max_length=40
        )
    if "description" in payload:
        contact.description = require_non_empty(payload.get("description"), "Description")
    if "region" in payload:
        contact.region = (payload.get("region") or "Verify for deployment location").strip()[:120]
    if "is_primary" in payload:
        contact.is_primary = bool(payload.get("is_primary"))
    if "display_order" in payload:
        try:
            contact.display_order = int(payload.get("display_order") or 0)
        except (TypeError, ValueError) as exc:
            raise ServiceError("Display order must be a valid integer.", 400) from exc

    db.session.commit()
    return contact


def delete_contact(contact_id: int) -> EmergencyContact:
    """Delete an emergency contact record."""
    contact = db.session.get(EmergencyContact, contact_id)
    if not contact:
        raise ServiceError("Emergency contact not found.", 404)
    db.session.delete(contact)
    db.session.commit()
    return contact


# =============================================================================
# SAFETY GUIDELINES MANAGEMENT
# =============================================================================


def _normalize_steps_list(raw_steps: Any, label: str) -> str:
    """Accept list of strings or newline-separated string and serialize to JSON."""
    if isinstance(raw_steps, list):
        steps = [str(item).strip() for item in raw_steps if str(item).strip()]
    elif isinstance(raw_steps, str):
        steps = [line.strip() for line in raw_steps.splitlines() if line.strip()]
    else:
        steps = []

    if not steps:
        raise ServiceError(f"{label} must contain at least one safety instruction.", 400)
    return json.dumps(steps)


def list_all_guidelines() -> list[SafetyGuideline]:
    """Return all safety guidelines (published and unpublished) for admin."""
    return SafetyGuideline.query.order_by(
        SafetyGuideline.display_order.asc(), SafetyGuideline.id.asc()
    ).all()


def create_guideline(payload: dict[str, Any]) -> SafetyGuideline:
    """Create a new disaster safety guideline."""
    disaster_type = require_non_empty(
        payload.get("disaster_type"), "Disaster type", max_length=80
    )
    if SafetyGuideline.query.filter_by(disaster_type=disaster_type).first():
        raise ServiceError(
            f"A safety guideline for '{disaster_type}' already exists.", 409
        )

    title = require_non_empty(payload.get("title"), "Guideline title", max_length=160)
    summary = require_non_empty(payload.get("summary"), "Summary")
    before_steps = _normalize_steps_list(payload.get("before_steps"), "Before steps")
    during_steps = _normalize_steps_list(payload.get("during_steps"), "During steps")
    after_steps = _normalize_steps_list(payload.get("after_steps"), "After steps")
    icon_name = (payload.get("icon_name") or "shield-exclamation").strip()[:60]
    is_published = bool(payload.get("is_published", True))
    try:
        display_order = int(payload.get("display_order", 0) or 0)
    except (TypeError, ValueError) as exc:
        raise ServiceError("Display order must be a valid integer.", 400) from exc

    guideline = SafetyGuideline(
        disaster_type=disaster_type,
        title=title,
        summary=summary,
        before_steps=before_steps,
        during_steps=during_steps,
        after_steps=after_steps,
        icon_name=icon_name,
        is_published=is_published,
        display_order=display_order,
    )
    db.session.add(guideline)
    db.session.commit()
    return guideline


def update_guideline(guideline_id: int, payload: dict[str, Any]) -> SafetyGuideline:
    """Update an existing safety guideline."""
    guideline = db.session.get(SafetyGuideline, guideline_id)
    if not guideline:
        raise ServiceError("Safety guideline not found.", 404)

    if "disaster_type" in payload:
        new_type = require_non_empty(
            payload.get("disaster_type"), "Disaster type", max_length=80
        )
        duplicate = SafetyGuideline.query.filter(
            SafetyGuideline.disaster_type == new_type,
            SafetyGuideline.id != guideline_id,
        ).first()
        if duplicate:
            raise ServiceError(
                f"A safety guideline for '{new_type}' already exists.", 409
            )
        guideline.disaster_type = new_type

    if "title" in payload:
        guideline.title = require_non_empty(
            payload.get("title"), "Guideline title", max_length=160
        )
    if "summary" in payload:
        guideline.summary = require_non_empty(payload.get("summary"), "Summary")
    if "before_steps" in payload:
        guideline.before_steps = _normalize_steps_list(
            payload.get("before_steps"), "Before steps"
        )
    if "during_steps" in payload:
        guideline.during_steps = _normalize_steps_list(
            payload.get("during_steps"), "During steps"
        )
    if "after_steps" in payload:
        guideline.after_steps = _normalize_steps_list(
            payload.get("after_steps"), "After steps"
        )
    if "icon_name" in payload:
        guideline.icon_name = (payload.get("icon_name") or "shield-exclamation").strip()[:60]
    if "is_published" in payload:
        guideline.is_published = bool(payload.get("is_published"))
    if "display_order" in payload:
        try:
            guideline.display_order = int(payload.get("display_order") or 0)
        except (TypeError, ValueError) as exc:
            raise ServiceError("Display order must be a valid integer.", 400) from exc

    db.session.commit()
    return guideline


def delete_guideline(guideline_id: int) -> SafetyGuideline:
    """Delete a safety guideline record."""
    guideline = db.session.get(SafetyGuideline, guideline_id)
    if not guideline:
        raise ServiceError("Safety guideline not found.", 404)
    db.session.delete(guideline)
    db.session.commit()
    return guideline
