"""Server-rendered HTML page routes for general users and administrators."""

from flask import Blueprint, redirect, render_template, session, url_for

from app.models import (
    ALERT_STATUSES,
    DISASTER_TYPES,
    EmergencyContact,
    SEVERITY_LEVELS,
    SafetyGuideline,
)
from app.routes.decorators import (
    get_current_user,
    page_admin_required,
    page_login_required,
)
from app.services.alert_service import get_alert_or_404, list_alerts
from app.services.report_service import get_user_report_stats, list_user_reports
from app.services.validators import ServiceError

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def home_page():
    """Render the landing page with active demo alerts, categories, contacts, and safety tips."""
    active_alerts = list_alerts(active_only=True, published_only=True, sort="latest")[:4]
    primary_contacts = (
        EmergencyContact.query.filter_by(is_primary=True)
        .order_by(EmergencyContact.display_order.asc())
        .all()
    )
    guidelines = (
        SafetyGuideline.query.filter_by(is_published=True)
        .order_by(SafetyGuideline.display_order.asc())
        .limit(5)
        .all()
    )
    return render_template(
        "index.html",
        active_alerts=active_alerts,
        primary_contacts=primary_contacts,
        guidelines=guidelines,
        disaster_types=DISASTER_TYPES,
    )


@pages_bp.get("/dashboard")
@page_login_required
def user_dashboard_page():
    """Render the authenticated User Dashboard with personal report stats and latest alerts."""
    user = get_current_user()
    stats = get_user_report_stats(user.id)
    recent_reports = list_user_reports(user.id)[:4]
    latest_alerts = list_alerts(active_only=True, published_only=True, sort="latest")[:4]
    return render_template(
        "dashboard.html",
        stats=stats,
        recent_reports=recent_reports,
        latest_alerts=latest_alerts,
    )


@pages_bp.get("/alerts")
def alerts_page():
    """Render the interactive Disaster Alert Dashboard."""
    return render_template(
        "alerts.html",
        disaster_types=DISASTER_TYPES,
        severity_levels=SEVERITY_LEVELS,
        alert_statuses=ALERT_STATUSES,
    )


@pages_bp.get("/alerts/<int:alert_id>")
def alert_detail_page(alert_id: int):
    """Render full details for a single disaster alert."""
    user = get_current_user()
    published_only = not (user and user.role == "admin")
    try:
        alert = get_alert_or_404(alert_id, published_only=published_only)
    except ServiceError:
        return (
            render_template(
                "error.html",
                code=404,
                title="Alert Not Found",
                message="The requested disaster alert could not be found or has been removed.",
            ),
            404,
        )

    primary_contacts = (
        EmergencyContact.query.filter_by(is_primary=True)
        .order_by(EmergencyContact.display_order.asc())
        .all()
    )
    return render_template(
        "alert_detail.html",
        alert=alert,
        primary_contacts=primary_contacts,
    )


@pages_bp.get("/report")
@page_login_required
def report_page():
    """Render the Disaster Reporting form."""
    return render_template("report.html", disaster_types=DISASTER_TYPES)


@pages_bp.get("/my-reports")
@page_login_required
def my_reports_page():
    """Render the dedicated My Reports tracking page."""
    return render_template("my_reports.html")


@pages_bp.get("/profile")
@page_login_required
def profile_page():
    """Render the authenticated user's profile and password settings page."""
    user = get_current_user()
    stats = get_user_report_stats(user.id)
    return render_template("profile.html", stats=stats)


@pages_bp.get("/contacts")
def contacts_page():
    """Render the Emergency Contacts directory."""
    return render_template("contacts.html")


@pages_bp.get("/guidelines")
def guidelines_page():
    """Render the Safety Guidelines page (Before, During, After)."""
    return render_template("guidelines.html")


@pages_bp.get("/login")
def login_page():
    """Render normal User Login page (or redirect already signed-in users)."""
    user = get_current_user()
    if user:
        return redirect(
            url_for("pages.admin_dashboard_page")
            if user.role == "admin"
            else url_for("pages.user_dashboard_page")
        )
    return render_template("login.html")


@pages_bp.get("/register")
def register_page():
    """Render registration page (or redirect authenticated users)."""
    user = get_current_user()
    if user:
        return redirect(
            url_for("pages.admin_dashboard_page")
            if user.role == "admin"
            else url_for("pages.user_dashboard_page")
        )
    return render_template("register.html")


@pages_bp.get("/logout")
def logout_page():
    """Clear session and return to home page."""
    session.clear()
    return redirect(url_for("pages.home_page"))


# =============================================================================
# SEPARATE ADMIN PORTAL ROUTES
# =============================================================================


@pages_bp.get("/admin/login")
def admin_login_page():
    """Render the dedicated password-protected Admin Login page."""
    user = get_current_user()
    if user and user.role == "admin":
        return redirect(url_for("pages.admin_dashboard_page"))
    return render_template("admin/login.html", non_admin_signed_in=bool(user))


@pages_bp.get("/admin/logout")
def admin_logout_page():
    """Invalidate administrator session and return to Admin Login."""
    session.clear()
    return redirect(url_for("pages.admin_login_page"))


@pages_bp.get("/admin")
@page_admin_required
def admin_root_redirect():
    """Redirect /admin to /admin/dashboard."""
    return redirect(url_for("pages.admin_dashboard_page"))


def _render_admin_console(initial_tab: str):
    return render_template(
        "admin/console.html",
        initial_tab=initial_tab,
        disaster_types=DISASTER_TYPES,
        severity_levels=SEVERITY_LEVELS,
        alert_statuses=ALERT_STATUSES,
    )


@pages_bp.get("/admin/dashboard")
@page_admin_required
def admin_dashboard_page():
    """Render the Admin Operations Overview dashboard."""
    return _render_admin_console("overview")


@pages_bp.get("/admin/alerts")
@page_admin_required
def admin_alerts_page():
    """Render Admin Disaster Alert Management."""
    return _render_admin_console("alerts")


@pages_bp.get("/admin/reports")
@page_admin_required
def admin_reports_page():
    """Render Admin Disaster Report Management."""
    return _render_admin_console("reports")


@pages_bp.get("/admin/users")
@page_admin_required
def admin_users_page():
    """Render Admin User Account Management."""
    return _render_admin_console("users")


@pages_bp.get("/admin/emergency-contacts")
@page_admin_required
def admin_contacts_page():
    """Render Admin Emergency Contact Management."""
    return _render_admin_console("contacts")


@pages_bp.get("/admin/safety-guidelines")
@page_admin_required
def admin_guidelines_page():
    """Render Admin Safety Guidelines Management."""
    return _render_admin_console("guidelines")
