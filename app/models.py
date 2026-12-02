"""SQLAlchemy ORM models for the Disaster Alert and Management System."""

from datetime import datetime, timezone
import json
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

SEVERITY_LEVELS = ("Low", "Moderate", "High", "Critical")
ALERT_STATUSES = ("Active", "Monitoring", "Resolved", "Inactive")
REPORT_STATUSES = ("Pending", "Approved", "Rejected")
DISASTER_TYPES = (
    "Flood",
    "Earthquake",
    "Cyclone",
    "Fire Emergency",
    "Landslide",
    "Other",
)


def utc_now_naive() -> datetime:
    """Return current UTC timestamp as naive datetime for MySQL DATETIME columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    """Registered system user (General User or Administrator)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), nullable=True, unique=True, index=True)
    email = db.Column(db.String(180), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum("user", "admin", name="user_role_enum"),
        nullable=False,
        default="user",
        index=True,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )

    alerts_created = db.relationship(
        "DisasterAlert",
        back_populates="creator",
        foreign_keys="DisasterAlert.created_by",
        lazy="dynamic",
    )
    reports = db.relationship(
        "DisasterReport",
        back_populates="reporter",
        foreign_keys="DisasterReport.user_id",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    reviewed_reports = db.relationship(
        "DisasterReport",
        back_populates="reviewer",
        foreign_keys="DisasterReport.reviewed_by",
        lazy="dynamic",
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store the user's password."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Verify a candidate password against the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self, include_stats: bool = False) -> dict[str, Any]:
        """Serialize user safely without exposing password_hash."""
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_stats:
            data["reports_count"] = self.reports.count()
            data["alerts_created_count"] = self.alerts_created.count()
        return data


class DisasterAlert(db.Model):
    """Official or demonstration disaster alert shown on dashboards."""

    __tablename__ = "disaster_alerts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    disaster_type = db.Column(db.String(80), nullable=False, index=True)
    location = db.Column(db.String(200), nullable=False)
    severity = db.Column(
        db.Enum(*SEVERITY_LEVELS, name="alert_severity_enum"),
        nullable=False,
        default="Moderate",
        index=True,
    )
    description = db.Column(db.Text, nullable=False)
    safety_instructions = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.Enum(*ALERT_STATUSES, name="alert_status_enum"),
        nullable=False,
        default="Active",
        index=True,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    is_published = db.Column(db.Boolean, nullable=False, default=True, index=True)
    occurred_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive, index=True)
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )

    creator = db.relationship(
        "User", back_populates="alerts_created", foreign_keys=[created_by]
    )
    source_reports = db.relationship(
        "DisasterReport",
        back_populates="converted_alert",
        foreign_keys="DisasterReport.converted_alert_id",
        lazy="dynamic",
    )

    def to_dict(self) -> dict[str, Any]:
        """Serialize disaster alert to JSON-friendly dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "disaster_type": self.disaster_type,
            "location": self.location,
            "severity": self.severity,
            "description": self.description,
            "safety_instructions": self.safety_instructions,
            "status": self.status,
            "is_active": bool(self.is_active),
            "is_published": bool(self.is_published),
            "occurred_at": self.occurred_at.isoformat() if self.occurred_at else None,
            "created_by": self.created_by,
            "creator_name": self.creator.full_name if self.creator else "System",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class DisasterReport(db.Model):
    """Incident report submitted by a registered general user."""

    __tablename__ = "disaster_reports"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    disaster_type = db.Column(db.String(80), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    reported_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive, index=True)
    image_path = db.Column(db.String(255), nullable=True)
    status = db.Column(
        db.Enum(*REPORT_STATUSES, name="report_status_enum"),
        nullable=False,
        default="Pending",
        index=True,
    )
    admin_remarks = db.Column(db.Text, nullable=True)
    reviewed_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at = db.Column(db.DateTime, nullable=True)
    converted_alert_id = db.Column(
        db.Integer,
        db.ForeignKey("disaster_alerts.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )

    reporter = db.relationship("User", back_populates="reports", foreign_keys=[user_id])
    reviewer = db.relationship(
        "User", back_populates="reviewed_reports", foreign_keys=[reviewed_by]
    )
    converted_alert = db.relationship(
        "DisasterAlert",
        back_populates="source_reports",
        foreign_keys=[converted_alert_id],
    )

    def to_dict(self, include_reporter: bool = True) -> dict[str, Any]:
        """Serialize disaster report to JSON-friendly dictionary."""
        data: dict[str, Any] = {
            "id": self.id,
            "user_id": self.user_id,
            "disaster_type": self.disaster_type,
            "location": self.location,
            "description": self.description,
            "reported_at": self.reported_at.isoformat() if self.reported_at else None,
            "image_path": self.image_path,
            "image_url": f"/uploads/{self.image_path}" if self.image_path else None,
            "status": self.status,
            "admin_remarks": self.admin_remarks,
            "reviewed_by": self.reviewed_by,
            "reviewer_name": self.reviewer.full_name if self.reviewer else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "converted_alert_id": self.converted_alert_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_reporter and self.reporter:
            data["reporter"] = {
                "id": self.reporter.id,
                "full_name": self.reporter.full_name,
                "email": self.reporter.email,
            }
        return data


class EmergencyContact(db.Model):
    """Emergency helpline numbers stored in MySQL."""

    __tablename__ = "emergency_contacts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True)
    phone_number = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, nullable=False)
    region = db.Column(
        db.String(120), nullable=False, default="Verify for deployment location"
    )
    is_primary = db.Column(db.Boolean, nullable=False, default=False)
    display_order = db.Column(db.Integer, nullable=False, default=0, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )

    def to_dict(self) -> dict[str, Any]:
        """Serialize emergency contact record."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "phone_number": self.phone_number,
            "description": self.description,
            "region": self.region,
            "is_primary": bool(self.is_primary),
            "display_order": self.display_order,
        }


class SafetyGuideline(db.Model):
    """Preparedness and safety instructions organized into Before, During, After."""

    __tablename__ = "safety_guidelines"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    disaster_type = db.Column(db.String(80), nullable=False, unique=True)
    title = db.Column(db.String(160), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    before_steps = db.Column(db.Text, nullable=False)
    during_steps = db.Column(db.Text, nullable=False)
    after_steps = db.Column(db.Text, nullable=False)
    icon_name = db.Column(db.String(60), nullable=False, default="shield-exclamation")
    is_published = db.Column(db.Boolean, nullable=False, default=True, index=True)
    display_order = db.Column(db.Integer, nullable=False, default=0, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive
    )

    @staticmethod
    def _parse_steps(raw: str) -> list[str]:
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, list) else []
        except (TypeError, ValueError):
            return []

    def to_dict(self) -> dict[str, Any]:
        """Serialize safety guideline with decoded Before/During/After lists."""
        return {
            "id": self.id,
            "disaster_type": self.disaster_type,
            "title": self.title,
            "summary": self.summary,
            "before_steps": self._parse_steps(self.before_steps),
            "during_steps": self._parse_steps(self.during_steps),
            "after_steps": self._parse_steps(self.after_steps),
            "icon_name": self.icon_name,
            "is_published": bool(self.is_published),
            "display_order": self.display_order,
        }


class AdminActivityLog(db.Model):
    """Audit trail of administrative actions for the Admin Dashboard."""

    __tablename__ = "admin_activity_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    admin_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(60), nullable=False)
    target_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_naive, index=True)

    admin = db.relationship("User", foreign_keys=[admin_id])

    def to_dict(self) -> dict[str, Any]:
        """Serialize admin activity log entry."""
        return {
            "id": self.id,
            "admin_id": self.admin_id,
            "admin_name": self.admin.full_name if self.admin else "System",
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "details": self.details,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
