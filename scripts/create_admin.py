"""Secure administrator account creation script.

Usage:
    python scripts/create_admin.py
    python scripts/create_admin.py --email admin@example.com --username admin --name "Admin User"
"""

import argparse
from getpass import getpass
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db
from app.models import User


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or update an administrator account.")
    parser.add_argument("--name", default=os.environ.get("ADMIN_NAME"), help="Administrator full name")
    parser.add_argument("--email", default=os.environ.get("ADMIN_EMAIL"), help="Administrator email")
    parser.add_argument("--username", default=os.environ.get("ADMIN_USERNAME"), help="Administrator username")
    parser.add_argument("--password", default=None, help="Administrator password (optional; prompts securely if omitted)")
    parser.add_argument("--use-env-password", action="store_true", help="Use ADMIN_PASSWORD from .env without prompting")
    args = parser.parse_args()

    name = (args.name or input("Administrator Full Name: ")).strip()
    email = (args.email or input("Administrator Email: ")).strip().lower()
    username = (args.username or input("Administrator Username (optional): ")).strip().lower() or None

    if args.password:
        password = args.password
    elif args.use_env_password and os.environ.get("ADMIN_PASSWORD"):
        password = os.environ["ADMIN_PASSWORD"]
    else:
        password = getpass("Administrator Password (min 6 chars): ")
        confirm = getpass("Confirm Password: ")
        if password != confirm:
            print("Error: Passwords do not match.")
            sys.exit(1)

    if not name or not email or len(password) < 6:
        print("Error: Name, valid email, and password (at least 6 characters) are required.")
        sys.exit(1)

    app = create_app()
    with app.app_context():
        db.create_all()
        user = User.query.filter_by(email=email).first()
        if user:
            user.full_name = name
            user.username = username
            user.role = "admin"
            user.is_active = True
            user.set_password(password)
            db.session.commit()
            print(f"Updated existing administrator account: {email} (username: {username or 'N/A'})")
        else:
            if username and User.query.filter_by(username=username).first():
                print(f"Error: Username '{username}' is already taken.")
                sys.exit(1)
            user = User(
                full_name=name,
                username=username,
                email=email,
                role="admin",
                is_active=True,
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            print(f"Created new administrator account: {email} (username: {username or 'N/A'})")


if __name__ == "__main__":
    main()
