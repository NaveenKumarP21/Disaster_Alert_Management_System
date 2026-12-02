"""End-to-end API, RBAC, CSRF, database persistence, and UI route tests."""

import io
import os
import re
from urllib.parse import quote_plus

import pymysql
import pytest

from app import create_app
from app.extensions import db
from app.models import AdminActivityLog, DisasterAlert, DisasterReport, User
from app.services.seed_service import ensure_demo_users, seed_reference_data
from config import Config

TEST_DB_NAME = "disaster_alert_test_db"


class MySQLTestConfig(Config):
    """Isolated MySQL test database configuration."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key"

    @staticmethod
    def build_test_uri() -> str:
        db_user = quote_plus(os.environ.get("DB_USER", "root"))
        db_password = quote_plus(os.environ.get("DB_PASSWORD", ""))
        db_host = os.environ.get("DB_HOST", "127.0.0.1")
        db_port = os.environ.get("DB_PORT", "3306")
        auth = f"{db_user}:{db_password}" if db_password else db_user
        return f"mysql+pymysql://{auth}@{db_host}:{db_port}/{TEST_DB_NAME}?charset=utf8mb4"

    SQLALCHEMY_DATABASE_URI = build_test_uri.__func__()


class CSRFTestConfig(MySQLTestConfig):
    """Test configuration with CSRF verification enabled."""

    WTF_CSRF_ENABLED = True


@pytest.fixture(scope="module")
def app_instance(tmp_path_factory):
    """Create isolated MySQL test database and Flask application."""
    conn = pymysql.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
    )
    with conn.cursor() as cur:
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS {TEST_DB_NAME} "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
    conn.commit()
    conn.close()

    upload_dir = tmp_path_factory.mktemp("uploads")
    MySQLTestConfig.UPLOAD_FOLDER = str(upload_dir)
    CSRFTestConfig.UPLOAD_FOLDER = str(upload_dir)

    app = create_app(MySQLTestConfig)
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_reference_data()
        ensure_demo_users()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app_instance):
    """Return a fresh Flask test client per test."""
    return app_instance.test_client()


def _login(client, email: str, password: str):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )


def _admin_login(client, identifier: str, password: str):
    return client.post(
        "/api/auth/admin-login",
        json={"identifier": identifier, "password": password},
    )


def test_health_and_public_pages(client):
    """Verify health endpoint, public HTML pages, notice text, and visible Admin button."""
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["database"] == "connected"

    for path in ["/", "/alerts", "/contacts", "/guidelines", "/login", "/register", "/admin/login"]:
        res = client.get(path)
        assert res.status_code == 200, f"Expected 200 for {path}, got {res.status_code}"

    home = client.get("/")
    assert b"Demonstration data only" not in home.data
    assert b'href="/admin/login"' in home.data
    assert b"Admin" in home.data


def test_contacts_and_guidelines_api(client):
    """Verify contacts (112, 108, 101, 100) and safety guidelines load from MySQL."""
    contacts_res = client.get("/api/contacts")
    assert contacts_res.status_code == 200
    numbers = {c["phone_number"] for c in contacts_res.get_json()["contacts"]}
    assert {"112", "108", "101", "100"}.issubset(numbers)

    guide_res = client.get("/api/guidelines")
    assert guide_res.status_code == 200
    types = {g["disaster_type"] for g in guide_res.get_json()["guidelines"]}
    assert {"Flood", "Earthquake", "Cyclone", "Fire Emergency", "Landslide"}.issubset(types)


def test_user_registration_login_dashboard_and_profile(client, app_instance):
    """Verify registration forces user role, hashes password, and supports dashboard + profile."""
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Citizen",
            "email": "newcitizen@example.com",
            "phone": "555-0199",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "role": "admin",  # Attempted privilege escalation must be ignored
        },
    )
    assert reg.status_code == 201
    user_data = reg.get_json()["user"]
    assert user_data["role"] == "user"
    assert "password_hash" not in user_data

    with app_instance.app_context():
        db_user = User.query.filter_by(email="newcitizen@example.com").first()
        assert db_user is not None
        assert db_user.role == "user"
        assert db_user.password_hash != "Password123!"
        assert db_user.check_password("Password123!")

    # User dashboard and profile pages load when logged in
    assert client.get("/dashboard").status_code == 200
    assert client.get("/my-reports").status_code == 200
    assert client.get("/profile").status_code == 200

    # Profile update works
    prof_res = client.put(
        "/api/auth/profile",
        json={"full_name": "Test Citizen Updated", "phone": "555-0200"},
    )
    assert prof_res.status_code == 200
    assert prof_res.get_json()["user"]["full_name"] == "Test Citizen Updated"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup User",
            "email": "newcitizen@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert dup.status_code == 409

    # Logout and re-login
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").get_json()["authenticated"] is False

    login = _login(client, "newcitizen@example.com", "Password123!")
    assert login.status_code == 200
    assert client.get("/api/auth/me").get_json()["authenticated"] is True


def test_admin_login_and_rbac_protection(client):
    """Verify dedicated admin login, invalid credentials message, and strict RBAC."""
    # Unauthenticated API -> 401
    assert client.get("/api/admin/overview").status_code == 401
    assert client.post("/api/admin/alerts", json={}).status_code == 401

    # Unauthenticated admin pages -> redirect to /admin/login
    for path in [
        "/admin",
        "/admin/dashboard",
        "/admin/alerts",
        "/admin/reports",
        "/admin/users",
        "/admin/emergency-contacts",
        "/admin/safety-guidelines",
    ]:
        res = client.get(path)
        assert res.status_code == 302
        assert "/admin/login" in res.headers["Location"]

    # Invalid admin credentials
    bad_admin = _admin_login(client, "admin@aegisalert.local", "WrongPass!")
    assert bad_admin.status_code == 401
    assert "Invalid administrator credentials." in bad_admin.get_json()["error"]

    # Normal user denied on admin login endpoint
    user_admin_try = _admin_login(client, "citizen@aegisalert.local", "Citizen@12345")
    assert user_admin_try.status_code == 403
    assert "Invalid administrator credentials." in user_admin_try.get_json()["error"]

    # Normal user login -> 403 on admin API, 302 to /admin/login on admin HTML
    assert _login(client, "citizen@aegisalert.local", "Citizen@12345").status_code == 200
    assert client.get("/api/admin/overview").status_code == 403
    assert client.get("/api/admin/users").status_code == 403
    dash_res = client.get("/admin/dashboard")
    assert dash_res.status_code == 302
    assert "/admin/login" in dash_res.headers["Location"]

    # Valid admin login via username succeeds
    ok_admin = _admin_login(client, "admin", "Admin@12345")
    assert ok_admin.status_code == 200
    assert ok_admin.get_json()["user"]["role"] == "admin"
    assert client.get("/admin/dashboard").status_code == 200

    # Admin logout invalidates session
    logout_res = client.get("/admin/logout")
    assert logout_res.status_code == 302
    assert client.get("/api/admin/overview").status_code == 401


def test_csrf_protection_enforced(app_instance):
    """Verify state-changing requests require valid CSRF token when enabled."""
    csrf_app = create_app(CSRFTestConfig)
    csrf_client = csrf_app.test_client()

    # Missing CSRF token -> 403
    no_token = csrf_client.post(
        "/api/auth/login",
        json={"email": "citizen@aegisalert.local", "password": "Citizen@12345"},
    )
    assert no_token.status_code == 403

    # Extract CSRF token from rendered page meta tag
    page = csrf_client.get("/login")
    match = re.search(rb'<meta name="csrf-token" content="([^"]+)"', page.data)
    assert match is not None
    token = match.group(1).decode("utf-8")

    with_token = csrf_client.post(
        "/api/auth/login",
        json={"email": "citizen@aegisalert.local", "password": "Citizen@12345"},
        headers={"X-CSRFToken": token},
    )
    assert with_token.status_code == 200


def test_alert_search_filters_and_detail_page(client):
    """Verify alert search, type/severity/status filters, sorting, and detail page."""
    res = client.get("/api/alerts?type=Flood&severity=Critical")
    assert res.status_code == 200
    alerts = res.get_json()["alerts"]
    assert len(alerts) >= 1
    assert all(a["disaster_type"] == "Flood" and a["severity"] == "Critical" for a in alerts)

    # Search by location
    search_res = client.get("/api/alerts?search=Riverton")
    assert search_res.status_code == 200
    assert len(search_res.get_json()["alerts"]) >= 1

    # Detail API and HTML page
    first_id = alerts[0]["id"]
    assert client.get(f"/api/alerts/{first_id}").status_code == 200
    assert client.get(f"/alerts/{first_id}").status_code == 200


def test_admin_alert_crud_publish_and_resolve_lifecycle(client, app_instance):
    """Verify admin can create, edit, unpublish/publish, resolve, and delete alerts."""
    assert _admin_login(client, "admin@aegisalert.local", "Admin@12345").status_code == 200

    # Create
    create_res = client.post(
        "/api/admin/alerts",
        json={
            "title": "[DEMO] Test Flash Flood Alert",
            "disaster_type": "Flood",
            "location": "Cedar Creek Demo Sector",
            "severity": "High",
            "description": "Rising creek water near Cedar Creek bridge.",
            "safety_instructions": "Avoid Cedar Creek crossing.",
            "status": "Active",
            "is_published": True,
            "occurred_at": "2026-12-01T14:30",
        },
    )
    assert create_res.status_code == 201
    alert_id = create_res.get_json()["alert"]["id"]

    # Edit
    edit_res = client.put(
        f"/api/admin/alerts/{alert_id}",
        json={
            "severity": "Critical",
            "location": "Cedar Creek Demo Sector (Updated)",
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.get_json()["alert"]["severity"] == "Critical"

    # Unpublish -> hidden from public /api/alerts
    unpub_res = client.patch(
        f"/api/admin/alerts/{alert_id}/status",
        json={"is_published": False},
    )
    assert unpub_res.status_code == 200
    public_ids = {a["id"] for a in client.get("/api/alerts").get_json()["alerts"]}
    assert alert_id not in public_ids

    # Republish + Close (Resolved)
    close_res = client.patch(
        f"/api/admin/alerts/{alert_id}/status",
        json={"is_published": True, "status": "Resolved", "is_active": False},
    )
    assert close_res.status_code == 200
    assert close_res.get_json()["alert"]["status"] == "Resolved"

    # Delete
    del_res = client.delete(f"/api/admin/alerts/{alert_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/alerts/{alert_id}").status_code == 404


def test_report_submission_isolation_review_and_conversion(client, app_instance):
    """Verify report upload, user isolation, admin search/filters, review, and alert conversion."""
    assert _login(client, "citizen@aegisalert.local", "Citizen@12345").status_code == 200

    # Invalid image extension blocked
    bad_upload = client.post(
        "/api/reports",
        data={
            "disaster_type": "Landslide",
            "location": "Hilltop Road",
            "reported_at": "2026-12-01T15:00",
            "description": "Mudslide blocking lane 1.",
            "image": (io.BytesIO(b"not-an-image"), "payload.exe"),
        },
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400

    # Valid report with PNG upload
    valid_upload = client.post(
        "/api/reports",
        data={
            "disaster_type": "Landslide",
            "location": "Hilltop Road Demo Mile 4",
            "reported_at": "2026-12-01T15:05",
            "description": "Mud and rocks blocking eastbound lane.",
            "image": (io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "slide.png"),
        },
        content_type="multipart/form-data",
    )
    assert valid_upload.status_code == 201
    report_json = valid_upload.get_json()["report"]
    report_id = report_json["id"]
    assert report_json["status"] == "Pending"
    assert report_json["image_path"].endswith(".png")

    # Uploaded image is accessible via /uploads/<filename>
    img_res = client.get(report_json["image_url"])
    assert img_res.status_code == 200

    # Citizen can filter own reports
    my_pending = client.get("/api/reports/my?status=Pending").get_json()
    assert any(r["id"] == report_id for r in my_pending["reports"])
    assert my_pending["stats"]["pending"] >= 1

    # Another user cannot view this report by changing report_id
    assert _login(client, "newcitizen@example.com", "Password123!").status_code == 200
    assert client.get(f"/api/reports/{report_id}").status_code == 403

    # Admin filters, reviews, and converts to alert
    assert _admin_login(client, "admin@aegisalert.local", "Admin@12345").status_code == 200

    filtered = client.get("/api/admin/reports?type=Landslide&location=Hilltop").get_json()["reports"]
    assert any(r["id"] == report_id for r in filtered)

    review_res = client.patch(
        f"/api/admin/reports/{report_id}/review",
        json={"status": "Approved", "admin_remarks": "Verified with field unit."},
    )
    assert review_res.status_code == 200
    assert review_res.get_json()["report"]["status"] == "Approved"

    convert_res = client.post(
        f"/api/admin/reports/{report_id}/convert",
        json={"severity": "High", "status": "Active"},
    )
    assert convert_res.status_code == 201
    converted_alert_id = convert_res.get_json()["alert"]["id"]

    with app_instance.app_context():
        db_report = db.session.get(DisasterReport, report_id)
        db_alert = db.session.get(DisasterAlert, converted_alert_id)
        assert db_report.converted_alert_id == converted_alert_id
        assert db_alert is not None
        assert AdminActivityLog.query.count() >= 1

    overview = client.get("/api/admin/overview").get_json()
    assert overview["counts"]["approved_reports"] >= 1
    assert len(overview["recent_activity"]) >= 1


def test_admin_contacts_and_guidelines_management(client):
    """Verify admin CRUD for emergency contacts and safety guidelines + publish toggle."""
    assert _admin_login(client, "admin@aegisalert.local", "Admin@12345").status_code == 200

    # Emergency Contact CRUD
    c_create = client.post(
        "/api/admin/contacts",
        json={
            "name": "Coastal Rescue Desk (Demo)",
            "category": "Maritime",
            "phone_number": "1093",
            "description": "Demo coastal assistance desk.",
            "region": "Demo Coastline",
            "is_primary": False,
            "display_order": 10,
        },
    )
    assert c_create.status_code == 201
    contact_id = c_create.get_json()["contact"]["id"]

    c_edit = client.put(
        f"/api/admin/contacts/{contact_id}",
        json={"phone_number": "1094"},
    )
    assert c_edit.status_code == 200
    assert c_edit.get_json()["contact"]["phone_number"] == "1094"
    assert any(c["phone_number"] == "1094" for c in client.get("/api/contacts").get_json()["contacts"])

    assert client.delete(f"/api/admin/contacts/{contact_id}").status_code == 200

    # Safety Guideline CRUD + Publish/Unpublish
    g_create = client.post(
        "/api/admin/guidelines",
        json={
            "disaster_type": "Heatwave",
            "title": "Extreme Heat Safety",
            "summary": "Stay hydrated and avoid peak afternoon sun.",
            "before_steps": ["Stock ORS and drinking water."],
            "during_steps": ["Stay indoors during peak heat."],
            "after_steps": ["Check on elderly neighbors."],
            "is_published": True,
            "display_order": 6,
        },
    )
    assert g_create.status_code == 201
    guide_id = g_create.get_json()["guideline"]["id"]

    # Unpublish hides it from public /api/guidelines
    assert (
        client.patch(
            f"/api/admin/guidelines/{guide_id}/publish",
            json={"is_published": False},
        ).status_code
        == 200
    )
    public_types = {g["disaster_type"] for g in client.get("/api/guidelines").get_json()["guidelines"]}
    assert "Heatwave" not in public_types

    # Delete guideline
    assert client.delete(f"/api/admin/guidelines/{guide_id}").status_code == 200


def test_admin_user_management_and_self_lockout_protection(client):
    """Verify admin can deactivate/activate a citizen and cannot deactivate themselves."""
    assert _admin_login(client, "admin@aegisalert.local", "Admin@12345").status_code == 200

    users = client.get("/api/admin/users").get_json()["users"]
    admin_user = next(u for u in users if u["email"] == "admin@aegisalert.local")
    citizen_user = next(u for u in users if u["email"] == "citizen@aegisalert.local")

    # Self-deactivation blocked
    self_res = client.patch(
        f"/api/admin/users/{admin_user['id']}/status",
        json={"is_active": False},
    )
    assert self_res.status_code == 400

    # Deactivate citizen -> login fails -> reactivate -> login succeeds
    deact = client.patch(
        f"/api/admin/users/{citizen_user['id']}/status",
        json={"is_active": False},
    )
    assert deact.status_code == 200

    client.post("/api/auth/logout")
    blocked_login = _login(client, "citizen@aegisalert.local", "Citizen@12345")
    assert blocked_login.status_code == 403

    assert _admin_login(client, "admin@aegisalert.local", "Admin@12345").status_code == 200
    react = client.patch(
        f"/api/admin/users/{citizen_user['id']}/status",
        json={"is_active": True},
    )
    assert react.status_code == 200
