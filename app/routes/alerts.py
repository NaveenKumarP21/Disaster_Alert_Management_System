"""Public disaster alert REST API endpoints."""

from flask import Blueprint, jsonify, request

from app.routes.decorators import get_current_user, handle_api_errors
from app.services.alert_service import get_alert_or_404, list_alerts

alerts_bp = Blueprint("alerts_api", __name__, url_prefix="/api/alerts")


@alerts_bp.get("")
@handle_api_errors
def api_list_alerts():
    """Fetch published disaster alerts with optional search, filters, and sort order."""
    search = request.args.get("search")
    disaster_type = request.args.get("type")
    severity = request.args.get("severity")
    status = request.args.get("status")
    active_only = request.args.get("active_only", "false").lower() in ("1", "true", "yes")
    sort = request.args.get("sort", "latest")

    alerts = list_alerts(
        search=search,
        disaster_type=disaster_type,
        severity=severity,
        status=status,
        active_only=active_only,
        published_only=True,
        sort=sort,
    )
    return (
        jsonify(
            {
                "count": len(alerts),
                "alerts": [alert.to_dict() for alert in alerts],
            }
        ),
        200,
    )


@alerts_bp.get("/<int:alert_id>")
@handle_api_errors
def api_get_alert(alert_id: int):
    """Fetch full details for a single published disaster alert."""
    user = get_current_user()
    published_only = not (user and user.role == "admin")
    alert = get_alert_or_404(alert_id, published_only=published_only)
    return jsonify({"alert": alert.to_dict()}), 200
