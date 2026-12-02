"""Safety guidelines REST API endpoints."""

from flask import Blueprint, jsonify

from app.extensions import db
from app.models import SafetyGuideline

guidelines_bp = Blueprint("guidelines_api", __name__, url_prefix="/api/guidelines")


@guidelines_bp.get("")
def api_list_guidelines():
    """Return all published disaster safety guidelines ordered for display."""
    guidelines = (
        SafetyGuideline.query.filter_by(is_published=True)
        .order_by(SafetyGuideline.display_order.asc(), SafetyGuideline.id.asc())
        .all()
    )
    return (
        jsonify(
            {
                "count": len(guidelines),
                "guidelines": [g.to_dict() for g in guidelines],
            }
        ),
        200,
    )


@guidelines_bp.get("/<int:guideline_id>")
def api_get_guideline(guideline_id: int):
    """Return a single published safety guideline record."""
    guideline = db.session.get(SafetyGuideline, guideline_id)
    if not guideline or not guideline.is_published:
        return jsonify({"error": "Safety guideline not found."}), 404
    return jsonify({"guideline": guideline.to_dict()}), 200
