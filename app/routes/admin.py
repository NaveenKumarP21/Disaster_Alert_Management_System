"""Administrator REST API endpoints (strictly protected by role-based access)."""

from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models import DisasterReport, User

from app.routes.decorators import api_admin_required, get_current_user, handle_api_errors
from app.services.admin_service import (
    create_contact,
    create_guideline,
    delete_contact,
    delete_guideline,
    get_overview_metrics,
    get_user_detail,
    list_all_contacts,
    list_all_guidelines,
    list_users,
    log_admin_action,
    set_user_active_status,
    update_contact,
    update_guideline,
)
from app.services.alert_service import (
    create_alert,
    delete_alert,
    list_alerts,
    update_alert,
)
from app.services.report_service import (
    convert_report_to_alert,
    list_all_reports,
    review_report,
)

admin_bp = Blueprint("admin_api", __name__, url_prefix="/api/admin")


@admin_bp.get("/overview")
@api_admin_required
@handle_api_errors
def api_admin_overview():
    """Return dashboard summary counts, charts, recent reports, and activity logs."""
    return jsonify(get_overview_metrics()), 200


# =============================================================================
# DISASTER ALERTS MANAGEMENT
# =============================================================================


@admin_bp.get("/alerts")
@api_admin_required
@handle_api_errors
def api_admin_list_alerts():
    """Return all alerts (published and unpublished) for administrative management."""
    alerts = list_alerts(
        search=request.args.get("search"),
        disaster_type=request.args.get("type"),
        severity=request.args.get("severity"),
        status=request.args.get("status"),
        published_only=False,
        sort=request.args.get("sort", "latest"),
    )
    return jsonify({"count": len(alerts), "alerts": [a.to_dict() for a in alerts]}), 200


@admin_bp.post("/alerts")
@api_admin_required
@handle_api_errors
def api_admin_create_alert():
    """Create a new disaster alert."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    alert = create_alert(payload, created_by_id=admin_user.id)
    log_admin_action(
        admin_user.id,
        "Created Alert",
        "DisasterAlert",
        alert.id,
        f"Created {alert.severity} alert: {alert.title}",
    )
    return (
        jsonify(
            {
                "message": "Disaster alert created successfully.",
                "alert": alert.to_dict(),
            }
        ),
        201,
    )


@admin_bp.put("/alerts/<int:alert_id>")
@api_admin_required
@handle_api_errors
def api_admin_update_alert(alert_id: int):
    """Update an existing disaster alert."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    alert = update_alert(alert_id, payload)
    log_admin_action(
        admin_user.id,
        "Updated Alert",
        "DisasterAlert",
        alert.id,
        f"Updated alert #{alert.id}: {alert.title}",
    )
    return (
        jsonify(
            {
                "message": "Disaster alert updated successfully.",
                "alert": alert.to_dict(),
            }
        ),
        200,
    )


@admin_bp.patch("/alerts/<int:alert_id>/status")
@api_admin_required
@handle_api_errors
def api_admin_patch_alert_status(alert_id: int):
    """Publish/unpublish, activate/deactivate, or resolve an alert."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    allowed_patch = {}
    for key in ("status", "is_active", "is_published", "severity"):
        if key in payload:
            allowed_patch[key] = payload[key]

    alert = update_alert(alert_id, allowed_patch)
    log_admin_action(
        admin_user.id,
        "Changed Alert Status",
        "DisasterAlert",
        alert.id,
        f"Alert #{alert.id} status={alert.status}, active={alert.is_active}, published={alert.is_published}",
    )
    return (
        jsonify(
            {
                "message": "Alert updated successfully.",
                "alert": alert.to_dict(),
            }
        ),
        200,
    )


@admin_bp.delete("/alerts/<int:alert_id>")
@api_admin_required
@handle_api_errors
def api_admin_delete_alert(alert_id: int):
    """Delete an alert permanently."""
    admin_user = get_current_user()
    delete_alert(alert_id)
    log_admin_action(
        admin_user.id,
        "Deleted Alert",
        "DisasterAlert",
        alert_id,
        f"Deleted disaster alert #{alert_id}",
    )
    return jsonify({"message": "Disaster alert deleted successfully."}), 200


# =============================================================================
# DISASTER REPORT MANAGEMENT
# =============================================================================


@admin_bp.get("/reports")
@api_admin_required
@handle_api_errors
def api_admin_list_reports():
    """List all user-submitted disaster reports with search and filters."""
    reports = list_all_reports(
        status_filter=request.args.get("status"),
        search=request.args.get("search"),
        disaster_type=request.args.get("type"),
        location=request.args.get("location"),
    )
    return jsonify({"count": len(reports), "reports": [r.to_dict() for r in reports]}), 200


@admin_bp.patch("/reports/<int:report_id>/review")
@api_admin_required
@handle_api_errors
def api_admin_review_report(report_id: int):
    """Approve or reject a disaster report with administrative remarks."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    report = review_report(
        report_id=report_id,
        admin_user_id=admin_user.id,
        decision=payload.get("status") or payload.get("decision"),
        remarks=payload.get("admin_remarks"),
    )
    log_admin_action(
        admin_user.id,
        f"Report {report.status}",
        "DisasterReport",
        report.id,
        f"Marked report #{report.id} ({report.disaster_type}) as {report.status}",
    )
    return (
        jsonify(
            {
                "message": f"Report marked as {report.status}.",
                "report": report.to_dict(),
            }
        ),
        200,
    )


@admin_bp.delete("/reports/<int:report_id>")
@api_admin_required
@handle_api_errors
def api_admin_delete_report(report_id: int):
    """Permanently delete one user-submitted disaster report."""
    admin_user = get_current_user()
    report = db.session.get(DisasterReport, report_id)
    if report is None:
        return jsonify({"error": "Disaster report not found."}), 404
    image_path = report.image_path
    db.session.delete(report)
    db.session.commit()
    log_admin_action(admin_user.id, "Deleted Report", "DisasterReport", report_id,
                    f"Deleted disaster report #{report_id}")
    return jsonify({"message": "Disaster report deleted successfully."}), 200


@admin_bp.post("/reports/<int:report_id>/convert")
@api_admin_required
@handle_api_errors
def api_admin_convert_report(report_id: int):
    """Convert an approved disaster report into an active disaster alert."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    report, alert = convert_report_to_alert(
        report_id=report_id,
        admin_user_id=admin_user.id,
        payload=payload,
    )
    log_admin_action(
        admin_user.id,
        "Converted Report",
        "DisasterAlert",
        alert.id,
        f"Converted report #{report.id} into Alert #{alert.id}",
    )
    return (
        jsonify(
            {
                "message": "Report converted into an active disaster alert.",
                "report": report.to_dict(),
                "alert": alert.to_dict(),
            }
        ),
        201,
    )


# =============================================================================
# USER MANAGEMENT
# =============================================================================


@admin_bp.get("/users")
@api_admin_required
@handle_api_errors
def api_admin_list_users():
    """List registered users for administrative oversight."""
    users = list_users(
        search=request.args.get("search"),
        role=request.args.get("role"),
        status=request.args.get("status"),
    )
    return (
        jsonify(
            {
                "count": len(users),
                "users": [u.to_dict(include_stats=True) for u in users],
            }
        ),
        200,
    )


@admin_bp.get("/users/<int:user_id>")
@api_admin_required
@handle_api_errors
def api_admin_get_user(user_id: int):
    """Return detailed user profile and recent report activity."""
    return jsonify({"user": get_user_detail(user_id)}), 200


@admin_bp.patch("/users/<int:user_id>/status")
@api_admin_required
@handle_api_errors
def api_admin_toggle_user(user_id: int):
    """Activate or deactivate a user account."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    if "is_active" not in payload:
        return jsonify({"error": "'is_active' boolean field is required."}), 400
    updated = set_user_active_status(
        target_user_id=user_id,
        is_active=bool(payload["is_active"]),
        acting_admin_id=admin_user.id,
    )
    state_label = "activated" if updated.is_active else "deactivated"
    log_admin_action(
        admin_user.id,
        f"User {state_label.title()}",
        "User",
        updated.id,
        f"{state_label.title()} account {updated.email}",
    )
    return (
        jsonify(
            {
                "message": f"User account {state_label} successfully.",
                "user": updated.to_dict(include_stats=True),
            }
        ),
        200,
    )


@admin_bp.delete("/users/<int:user_id>")
@api_admin_required
@handle_api_errors
def api_admin_delete_user(user_id: int):
    """Delete a user account; admins and the currently logged-in account are protected."""
    admin_user = get_current_user()
    target = db.session.get(User, user_id)
    if target is None:
        return jsonify({"error": "User account not found."}), 404
    if target.id == admin_user.id:
        return jsonify({"error": "You cannot delete your own administrator account."}), 400
    if target.role == "admin":
        return jsonify({"error": "Administrator accounts cannot be deleted here."}), 400
    email = target.email
    db.session.delete(target)
    db.session.commit()
    log_admin_action(admin_user.id, "Deleted User", "User", user_id,
                    f"Deleted user account {email}")
    return jsonify({"message": "User account deleted successfully."}), 200


# =============================================================================
# EMERGENCY CONTACTS MANAGEMENT
# =============================================================================


@admin_bp.get("/contacts")
@api_admin_required
@handle_api_errors
def api_admin_list_contacts():
    """Return all emergency contacts for administrative management."""
    contacts = list_all_contacts()
    return (
        jsonify({"count": len(contacts), "contacts": [c.to_dict() for c in contacts]}),
        200,
    )


@admin_bp.post("/contacts")
@api_admin_required
@handle_api_errors
def api_admin_create_contact():
    """Create a new emergency contact."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    contact = create_contact(payload)
    log_admin_action(
        admin_user.id,
        "Created Contact",
        "EmergencyContact",
        contact.id,
        f"Added emergency contact: {contact.name} ({contact.phone_number})",
    )
    return (
        jsonify(
            {
                "message": "Emergency contact added successfully.",
                "contact": contact.to_dict(),
            }
        ),
        201,
    )


@admin_bp.put("/contacts/<int:contact_id>")
@api_admin_required
@handle_api_errors
def api_admin_update_contact(contact_id: int):
    """Update an existing emergency contact."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    contact = update_contact(contact_id, payload)
    log_admin_action(
        admin_user.id,
        "Updated Contact",
        "EmergencyContact",
        contact.id,
        f"Updated emergency contact: {contact.name} ({contact.phone_number})",
    )
    return (
        jsonify(
            {
                "message": "Emergency contact updated successfully.",
                "contact": contact.to_dict(),
            }
        ),
        200,
    )


@admin_bp.delete("/contacts/<int:contact_id>")
@api_admin_required
@handle_api_errors
def api_admin_delete_contact(contact_id: int):
    """Delete an emergency contact."""
    admin_user = get_current_user()
    delete_contact(contact_id)
    log_admin_action(
        admin_user.id,
        "Deleted Contact",
        "EmergencyContact",
        contact_id,
        f"Deleted emergency contact #{contact_id}",
    )
    return jsonify({"message": "Emergency contact deleted successfully."}), 200


# =============================================================================
# SAFETY GUIDELINES MANAGEMENT
# =============================================================================


@admin_bp.get("/guidelines")
@api_admin_required
@handle_api_errors
def api_admin_list_guidelines():
    """Return all safety guidelines (published and unpublished)."""
    guidelines = list_all_guidelines()
    return (
        jsonify(
            {"count": len(guidelines), "guidelines": [g.to_dict() for g in guidelines]}
        ),
        200,
    )


@admin_bp.post("/guidelines")
@api_admin_required
@handle_api_errors
def api_admin_create_guideline():
    """Create a new disaster safety guideline."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    guideline = create_guideline(payload)
    log_admin_action(
        admin_user.id,
        "Created Guideline",
        "SafetyGuideline",
        guideline.id,
        f"Added safety guideline for {guideline.disaster_type}",
    )
    return (
        jsonify(
            {
                "message": "Safety guideline created successfully.",
                "guideline": guideline.to_dict(),
            }
        ),
        201,
    )


@admin_bp.put("/guidelines/<int:guideline_id>")
@api_admin_required
@handle_api_errors
def api_admin_update_guideline(guideline_id: int):
    """Update an existing disaster safety guideline."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    guideline = update_guideline(guideline_id, payload)
    log_admin_action(
        admin_user.id,
        "Updated Guideline",
        "SafetyGuideline",
        guideline.id,
        f"Updated safety guideline: {guideline.disaster_type}",
    )
    return (
        jsonify(
            {
                "message": "Safety guideline updated successfully.",
                "guideline": guideline.to_dict(),
            }
        ),
        200,
    )


@admin_bp.patch("/guidelines/<int:guideline_id>/publish")
@api_admin_required
@handle_api_errors
def api_admin_toggle_guideline_publish(guideline_id: int):
    """Publish or unpublish a safety guideline."""
    admin_user = get_current_user()
    payload = request.get_json(silent=True) or {}
    if "is_published" not in payload:
        return jsonify({"error": "'is_published' boolean field is required."}), 400
    guideline = update_guideline(
        guideline_id, {"is_published": bool(payload["is_published"])}
    )
    state = "published" if guideline.is_published else "unpublished"
    log_admin_action(
        admin_user.id,
        f"Guideline {state.title()}",
        "SafetyGuideline",
        guideline.id,
        f"{state.title()} safety guideline for {guideline.disaster_type}",
    )
    return (
        jsonify(
            {
                "message": f"Safety guideline {state}.",
                "guideline": guideline.to_dict(),
            }
        ),
        200,
    )


@admin_bp.delete("/guidelines/<int:guideline_id>")
@api_admin_required
@handle_api_errors
def api_admin_delete_guideline(guideline_id: int):
    """Delete a safety guideline."""
    admin_user = get_current_user()
    delete_guideline(guideline_id)
    log_admin_action(
        admin_user.id,
        "Deleted Guideline",
        "SafetyGuideline",
        guideline_id,
        f"Deleted safety guideline #{guideline_id}",
    )
    return jsonify({"message": "Safety guideline deleted successfully."}), 200
