"""Disaster report submission, review, and conversion to disaster alerts."""

import os
from pathlib import Path
from typing import Any
from uuid import uuid4

from flask import current_app
from sqlalchemy import or_
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import DisasterAlert, DisasterReport, User, utc_now_naive
from app.services.validators import (
    ServiceError,
    parse_datetime_input,
    require_non_empty,
    validate_alert_status,
    validate_severity,
)


def _save_report_image(file_storage: FileStorage | None) -> str | None:
    """Validate and save an optional uploaded image, returning its stored filename."""
    if not file_storage or not file_storage.filename:
        return None

    safe_name = secure_filename(file_storage.filename)
    if "." not in safe_name:
        raise ServiceError("Uploaded file must have a valid image extension.", 400)

    ext = safe_name.rsplit(".", 1)[1].lower()
    allowed = current_app.config.get(
        "ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"}
    )
    if ext not in allowed:
        raise ServiceError(
            f"Unsupported image format '.{ext}'. Allowed: {', '.join(sorted(allowed))}.",
            400,
        )

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"report_{uuid4().hex}.{ext}"
    file_storage.save(os.fspath(upload_dir / stored_filename))
    return stored_filename


def submit_report(
    user_id: int,
    payload: dict[str, Any],
    image_file: FileStorage | None = None,
) -> DisasterReport:
    """Submit a new user disaster report stored in MySQL."""
    disaster_type = require_non_empty(
        payload.get("disaster_type"), "Disaster type", max_length=80
    )
    location = require_non_empty(payload.get("location"), "Location", max_length=200)
    description = require_non_empty(payload.get("description"), "Description")
    reported_at = parse_datetime_input(payload.get("reported_at"), default_now=True)

    image_filename = _save_report_image(image_file)

    report = DisasterReport(
        user_id=user_id,
        disaster_type=disaster_type,
        location=location,
        description=description,
        reported_at=reported_at,
        image_path=image_filename,
        status="Pending",
    )
    db.session.add(report)
    db.session.commit()
    return report


def list_user_reports(
    user_id: int, status_filter: str | None = None
) -> list[DisasterReport]:
    """Return reports submitted by the given user, optionally filtered by status."""
    query = DisasterReport.query.filter_by(user_id=user_id)
    if status_filter and status_filter.lower() != "all":
        query = query.filter(DisasterReport.status == status_filter)
    return query.order_by(DisasterReport.created_at.desc(), DisasterReport.id.desc()).all()


def get_user_report_stats(user_id: int) -> dict[str, int]:
    """Compute summary counts for the logged-in user's reports."""
    base = DisasterReport.query.filter_by(user_id=user_id)
    pending = base.filter_by(status="Pending").count()
    approved = base.filter_by(status="Approved").count()
    rejected = base.filter_by(status="Rejected").count()
    return {
        "total": pending + approved + rejected,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
    }


def list_all_reports(
    status_filter: str | None = None,
    search: str | None = None,
    disaster_type: str | None = None,
    location: str | None = None,
) -> list[DisasterReport]:
    """Return all reports for admin review with search, type, location, and status filters."""
    query = DisasterReport.query.outerjoin(User, DisasterReport.user_id == User.id)

    if status_filter and status_filter.strip() and status_filter.lower() != "all":
        query = query.filter(DisasterReport.status == status_filter.strip())

    if disaster_type and disaster_type.strip() and disaster_type.lower() != "all":
        query = query.filter(DisasterReport.disaster_type == disaster_type.strip())

    if location and location.strip():
        query = query.filter(DisasterReport.location.ilike(f"%{location.strip()}%"))

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                DisasterReport.disaster_type.ilike(term),
                DisasterReport.location.ilike(term),
                DisasterReport.description.ilike(term),
                User.full_name.ilike(term),
                User.email.ilike(term),
            )
        )

    return query.order_by(DisasterReport.created_at.desc(), DisasterReport.id.desc()).all()


def get_report_for_access(report_id: int, current_user: User) -> DisasterReport:
    """Fetch a report ensuring only the owner or an admin can view it."""
    report = db.session.get(DisasterReport, report_id)
    if not report:
        raise ServiceError("Disaster report not found.", 404)
    if current_user.role != "admin" and report.user_id != current_user.id:
        raise ServiceError("You do not have permission to view this report.", 403)
    return report


def review_report(
    report_id: int,
    admin_user_id: int,
    decision: str | None,
    remarks: str | None = None,
) -> DisasterReport:
    """Approve or reject a submitted disaster report with optional remarks."""
    report = db.session.get(DisasterReport, report_id)
    if not report:
        raise ServiceError("Disaster report not found.", 404)

    clean_decision = (decision or "").strip()
    if clean_decision not in ("Approved", "Rejected"):
        raise ServiceError("Decision must be either 'Approved' or 'Rejected'.", 400)

    report.status = clean_decision
    report.admin_remarks = (remarks or "").strip() or None
    report.reviewed_by = admin_user_id
    report.reviewed_at = utc_now_naive()
    db.session.commit()
    return report


def convert_report_to_alert(
    report_id: int,
    admin_user_id: int,
    payload: dict[str, Any] | None = None,
) -> tuple[DisasterReport, DisasterAlert]:
    """Convert an approved disaster report into an active DisasterAlert."""
    report = db.session.get(DisasterReport, report_id)
    if not report:
        raise ServiceError("Disaster report not found.", 404)

    if report.converted_alert_id:
        raise ServiceError(
            f"This report has already been converted into Alert #{report.converted_alert_id}.",
            409,
        )

    if report.status == "Rejected":
        raise ServiceError("Rejected reports cannot be converted into alerts.", 400)

    data = payload or {}
    default_title = f"[DEMO] {report.disaster_type} Alert - {report.location}"
    default_safety = (
        "Follow official local emergency guidance, avoid the affected zone, "
        "and keep emergency numbers (112 / 108 / 101 / 100) accessible."
    )

    title = require_non_empty(data.get("title") or default_title, "Alert title", max_length=200)
    severity = validate_severity(data.get("severity") or "High")
    status = validate_alert_status(data.get("status") or "Active")
    description = require_non_empty(
        data.get("description") or report.description, "Alert description"
    )
    safety_instructions = require_non_empty(
        data.get("safety_instructions") or default_safety, "Safety instructions"
    )

    alert = DisasterAlert(
        title=title,
        disaster_type=report.disaster_type,
        location=data.get("location") or report.location,
        severity=severity,
        description=description,
        safety_instructions=safety_instructions,
        status=status,
        is_active=status in ("Active", "Monitoring"),
        is_published=True,
        occurred_at=report.reported_at,
        created_by=admin_user_id,
    )
    db.session.add(alert)
    db.session.flush()

    if report.status != "Approved":
        report.status = "Approved"
        report.reviewed_by = admin_user_id
        report.reviewed_at = utc_now_naive()
        if not report.admin_remarks:
            report.admin_remarks = "Approved and published as a disaster alert."

    report.converted_alert_id = alert.id
    db.session.commit()
    return report, alert
