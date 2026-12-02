"""Emergency contacts REST API endpoint."""

from flask import Blueprint, jsonify

from app.models import EmergencyContact

contacts_bp = Blueprint("contacts_api", __name__, url_prefix="/api/contacts")


@contacts_bp.get("")
def api_list_contacts():
    """Return all emergency contact records ordered for display."""
    contacts = EmergencyContact.query.order_by(
        EmergencyContact.is_primary.desc(),
        EmergencyContact.display_order.asc(),
        EmergencyContact.id.asc(),
    ).all()
    return (
        jsonify(
            {
                "notice": "Emergency contact numbers should be verified for your deployment location.",
                "count": len(contacts),
                "contacts": [c.to_dict() for c in contacts],
            }
        ),
        200,
    )
