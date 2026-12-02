"""Initialize the MySQL database tables and seed demonstration data."""

import os
from pathlib import Path
import sys
from urllib.parse import quote_plus

import pymysql

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from app import create_app
from app.extensions import db
from app.services.seed_service import ensure_demo_users, seed_reference_data


def ensure_database_exists() -> None:
    """Create the target MySQL database if it does not yet exist."""
    db_name = os.environ.get("DB_NAME", "disaster_alert_db").strip()
    conn = pymysql.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


def main() -> None:
    if not os.environ.get("DATABASE_URL"):
        ensure_database_exists()
    app = create_app()
    with app.app_context():
        db.create_all()
        counts = seed_reference_data()
        users = ensure_demo_users()
        print(
            f"Database ready. Seeded contacts={counts['contacts']}, "
            f"guidelines={counts['guidelines']}, alerts={counts['alerts']}, "
            f"admin_created={users['admin']}, demo_user_created={users['demo_user']}."
        )


if __name__ == "__main__":
    main()
