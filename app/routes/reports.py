"""User disaster reporting REST API endpoints."""

from flask import Blueprint, jsonify, request

from app.routes.decorators import api_login_required, get_current_user, handle_api_errors
from app.services.report_service import (
    get_report_for_access,
    get_user_report_stats,
    list_user_reports,
    submit_report,
)

reports_bp = Blueprint("reports_api", __name__, url_prefix="/api/reports")


@reports_bp.get("/my")
@api_login_required
@handle_api_errors
def api_my_reports():
    """Return reports submitted by the logged-in user with optional status filter."""
    user = get_current_user()
    status_filter = request.args.get("status")
    reports = list_user_reports(user.id, status_filter=status_filter)
    stats = get_user_report_stats(user.id)
    return (
        jsonify(
            {
                "count": len(reports),
                "stats": stats,
                "reports": [report.to_dict(include_reporter=False) for report in reports],
            }
        ),
        200,
    )


@reports_bp.post("")
@api_login_required
@handle_api_errors
def api_create_report():
    """Submit a new disaster report with optional image upload."""
    user = get_current_user()
    if request.content_type and "multipart/form-data" in request.content_type:
        payload = request.form.to_dict()
        image_file = request.files.get("image")
    else:
        payload = request.get_json(silent=True) or {}
        image_file = None

    report = submit_report(user.id, payload, image_file=image_file)
    return (
        jsonify(
            {
                "message": f"Report #{report.id} submitted successfully and marked as Pending.",
                "report": report.to_dict(include_reporter=False),
            }
        ),
        201,
    )


@reports_bp.get("/<int:report_id>")
@api_login_required
@handle_api_errors
def api_get_report(report_id: int):
    """Return details for a report if owned by the user or viewed by an admin."""
    user = get_current_user()
    report = get_report_for_access(report_id, user)
    return jsonify({"report": report.to_dict()}), 200
