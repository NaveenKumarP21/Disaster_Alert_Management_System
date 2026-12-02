
# AegisAlert — Disaster Alert and Management System

A full-stack, responsive web application built with **Python (Flask)**, **MySQL (Flask-SQLAlchemy + Flask-Migrate)**, **HTML5/CSS3/JavaScript**, **Bootstrap 5**, and **Chart.js**.

> Emergency contact numbers shown in the directory should be verified for your deployment location.

## Features Implemented

### Public & General User Interface

- **Landing Page (`/`)**: System overview, prominent *View Active Alerts* CTA, active disaster alert feed, hazard categories, emergency contacts, safety tips, Login/Register buttons, and a persistent **Admin** portal button in the navigation bar.
- **User Dashboard (`/dashboard`)**: Personalized report statistics (Total, Pending, Approved, Rejected), latest published alerts, and quick actions.
- **Disaster Alert Dashboard (`/alerts`)**: Database-backed alerts with search (title, type, or location), filters (disaster type, severity, status), sorting, and severity badges (`Low`, `Moderate`, `High`, `Critical`).
- **Disaster Details (`/alerts/<id>`)**: Full alert description, affected location, timestamp, safety instructions, alert status, and emergency contacts.
- **Report a Disaster (`/report`)**: Authenticated users can submit reports with type, location, date/time, description, and optional photo upload (`PNG/JPG/WEBP/GIF`).
- **My Reports (`/my-reports`)**: Dedicated tracking table with Report ID, status filter (`All`, `Pending`, `Approved`, `Rejected`), admin remarks, and a *View Details* modal.
- **Emergency Contacts (`/contacts`)**: Organized directory featuring `112`, `108`, `101`, `100`, and regional disaster helplines with a local verification notice.
- **Safety Guidelines (`/guidelines`)**: Interactive **Before**, **During**, and **After** protocols for **Floods**, **Earthquakes**, **Cyclones**, **Fire Emergencies**, and **Landslides**.
- **User Authentication & Profile (`/login`, `/register`, `/profile`)**: Password hashing with Werkzeug, HTTP-only session cookies, CSRF protection, and profile/password management.
- **Light & Dark Theme Toggle**: Theme switcher persisted across the Public Website and Admin Panel.

### Separate Password-Protected Admin Panel (`/admin/login` → `/admin/dashboard`)

- **Dedicated Admin Login (`/admin/login`)**: Separate login screen accepting administrator email or username and password, with show/hide toggle, loading state, and backend role verification.
- **Admin Dashboard (`/admin/dashboard`)**: Database-backed KPI cards, interactive **Chart.js** charts, recent disaster reports, and a **Recent Administrative Activity** audit log (`admin_activity_logs`).
- **Disaster Alert Management (`/admin/alerts`)**: Create, edit, delete, publish/unpublish, activate/deactivate, and resolve/close alerts.
- **Disaster Report Management (`/admin/reports`)**: Search reports, filter by disaster type/location/status, review details, approve/reject with remarks, and convert verified reports into active alerts.
- **User Management (`/admin/users`)**: Search/filter registered users, inspect user details and submitted reports, and activate/deactivate accounts (protected against self-lockout and last-admin deactivation).
- **Emergency Contact Management (`/admin/emergency-contacts`)**: Add, edit, delete, and categorize emergency contacts.
- **Safety Guidelines Management (`/admin/safety-guidelines`)**: Add, edit, delete, and publish/unpublish safety guidelines.

## Technology Stack

- **Backend:** Python, Flask
- **Database:** MySQL
- **ORM & Migrations:** Flask-SQLAlchemy, Flask-Migrate
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Charts:** Chart.js
- **Containerization:** Docker
- **Container Orchestration:** Docker Compose
- **Testing:** pytest

## Project Folder Structure

```text
disaster-alert-management/
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes/
│   ├── services/
│   ├── static/
│   │   ├── css/
│   │   ├── images/
│   │   └── js/
│   └── templates/
├── database/
│   ├── schema.sql
│   └── seed.sql
├── scripts/
│   ├── create_admin.py
│   └── init_db.py
├── tests/
│   └── test_app.py
├── uploads/
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── compose.yaml
├── config.py
├── requirements.txt
├── run.py
└── pytest.ini
```

## Local Setup Instructions (Windows + VS Code)

### 1. Prerequisites

- **Python 3.11+** installed and added to PATH
- **MySQL 8.0+** or **XAMPP (MariaDB/MySQL)** running on port `3306`

### 2. Create and Activate Virtual Environment

Open a PowerShell terminal inside `disaster-alert-management`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configure `.env`

Copy `.env.example` to `.env` and update the MySQL credentials if needed:

```powershell
Copy-Item .env.example .env
```

### 4. Initialize the MySQL Database & Seed Sample Data

Make sure MySQL is running, for example by starting MySQL in the XAMPP Control Panel. Then run:

```powershell
python scripts\init_db.py
```

Alternatively, import `database\schema.sql` and `database\seed.sql` through MySQL CLI or phpMyAdmin, then run:

```powershell
flask --app run.py seed-db
```

### 5. Create an Administrator Account

The initialization process creates the configured administrator and demo citizen accounts using the settings in `.env` or the application’s defaults.

To create a custom administrator interactively, run:

```powershell
python scripts\create_admin.py
```

**Security:** Change any default or demonstration credentials before deploying the application publicly.

### 6. Run the Application Locally

```powershell
python run.py
```

- **Public Application URL:** `http://127.0.0.1:5000`
- **Admin Login URL:** `http://127.0.0.1:5000/admin/login`

## Run with Docker Compose

The project includes a Dockerfile and Docker Compose configuration to run the Flask application and MySQL database in separate containers.

### 1. Prerequisites

- Docker Desktop installed and running
- Git, if cloning the repository

### 2. Configure Docker Environment Variables

Create a file named `.env.docker` in the project root, alongside `compose.yaml`. Add the variables required by the Compose configuration:

```env
MYSQL_ROOT_PASSWORD=replace_with_a_secure_root_password
MYSQL_DATABASE=disaster_alert_db
MYSQL_USER=disaster_user
MYSQL_PASSWORD=replace_with_a_secure_database_password

DB_PASSWORD=replace_with_the_same_database_password
SECRET_KEY=replace_with_a_long_random_secret
```

Use your own secure values. `MYSQL_PASSWORD` and `DB_PASSWORD` must match. Do not commit `.env.docker` or publish its secrets.

### 3. Build and Start the Containers

```powershell
docker compose build
docker compose up -d
```

### 4. Check Container Status

```powershell
docker compose ps
```

Wait until the database reports as healthy and the web container is running.

### 5. Open the Application

- **Public Application URL:** `http://localhost:5000`
- **Admin Login URL:** `http://localhost:5000/admin/login`

### Useful Docker Commands

View container status:

```powershell
docker compose ps
```

View application logs:

```powershell
docker compose logs web
```

View database logs:

```powershell
docker compose logs db
```

Rebuild and restart after code changes:

```powershell
docker compose up -d --build
```

Stop the containers:

```powershell
docker compose down
```

Docker Compose uses persistent volumes for MySQL data and uploaded files. Stopping or recreating containers does not remove those volumes.

**Database initialization note:** The SQL initialization scripts are run by the MySQL image when the database volume is first created. If the volume already contains a database, those scripts will not automatically run again.

## Running Automated Tests

With the virtual environment activated, run:

```powershell
python -m pytest -v
```

## Security Notes

- Keep `.env` and `.env.docker` private.
- Never commit passwords, secret keys, or other credentials.
- Replace default/demo credentials before public deployment.
- Verify emergency contact information for the deployment location.
- Review application configuration and security settings before exposing the application to the internet.

## Cloud Deployment and CI/CD

The application has been containerized and tested locally using Docker Compose. Cloud deployment and GitHub Actions CI/CD are planned as the next stages of the project.