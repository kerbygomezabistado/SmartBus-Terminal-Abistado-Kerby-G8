# SmartBus Terminal – Transit Operations, Trip Scheduling & Ticketing System

**Live Deployed Application:** https://onrender.com  
**GitHub Repository:** https://github.com  
**Developer:** Abistado, Kerby Gomez (Section G8 — CSIT327)

---

## Core Feature: Trip & Bus Scheduling (F-08)
SmartBus Terminal is a web-based transit terminal management, ticketing, and boarding system built with Django 6 and Supabase (PostgreSQL), deployed on Render.
- **Terminal Managers** can create, view, update, and delete scheduled trips (`F-08`), configure terminals, routes, official fares, and 40-seat buses (`F-09`), monitor seat capacity freezes (`BR-01` / `BR-03`), enforce double-booking prevention (`BR-21`), and audit revenue and staff actions (`BR-29`).
- **Bus Drivers / Operators** can view only their assigned trips, update live trip statuses (`Scheduled` → `Boarding` → `Departed`), and verify passenger tickets at boarding (`F-06` / `F-07`) with duplicate-scan protection (`BR-14`).
- **Passengers (Public Kiosk)** can select routes and open seats (1–40) on the public kiosk (`/accounts/kiosk/`) to generate unique ticket codes (`F-01`–`F-05`).

---

## Test Accounts (Live & Local)

| Role | Username | Password | Access Scope |
| :--- | :--- | :--- | :--- |
| **Terminal Manager** | `Admin.admin` | `SmartBusManager123!` | Full access to Manager Dashboard, Trip CRUD (`/trips/`), Terminal/Route/Bus Setup (`/trips/setup/`), Driver Roster, and Audit Logs |
| **Bus Driver / Operator** | `driver1` | `SmartBusDriver123!` | Driver Dashboard (ticket verification), own assigned trips, and live trip status updates |
| **Passenger (Public)** | *No login required* | *N/A* | Public Passenger Ticketing Kiosk (`/accounts/kiosk/`) |

---

## Security & Data Integrity Highlights
- **Security & Access Control:** `@login_required` on all staff endpoints, strict role enforcement (`BR-09`), driver ownership verification (`403 Forbidden` on unauthorized trip IDs), CSRF protection on all `POST` forms, `WhiteNoise` static file serving, and `SECRET_KEY` / `DEBUG` / `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` controlled via environment variables.
- **Validation & Error Handling:** Server-side enforcement of business rules (`BR-01`, `BR-08`, `BR-14`, `BR-20`, `BR-21`, `BR-22`, `BR-23`), past-departure prevention, and custom `404.html` and `500.html` templates when `DEBUG=False`.
- **Data Integrity:** `MinValueValidator` / `MaxValueValidator`, database-level `UniqueConstraint`s for bus and driver schedules, `PROTECT` foreign keys, `select_related` query optimization, and `transaction.atomic()` wrappers.

---

## Local Setup Instructions
1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd SmartBus-Terminal-Abistado-Kerby-G8
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python -m venv smartbus_venv
   smartbus_venv\Scripts\activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure environment variables:** Create a `.env` file in the root folder with `SECRET_KEY`, `DEBUG=True`, `ALLOWED_HOSTS=127.0.0.1,localhost`, and your PostgreSQL/Supabase credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
5. **Apply migrations and run the server:**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

## Running Automated Tests
Run the Django test suite to verify validation, business rules, role-based permissions, and access control:
```bash
python manage.py test
```

---

## Deployment Steps (Render + Supabase)
1. **Database:** Provision a Supabase PostgreSQL project and obtain the session pooler connection values (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT=5432`).
2. **Render Web Service:** Create a new Python 3 Web Service connected to this GitHub repository (`main` branch):
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate`
   - **Start Command:** `gunicorn smartbus_project.wsgi:application`
3. **Environment Variables:** Set `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=.onrender.com`, `CSRF_TRUSTED_ORIGINS=https://*.onrender.com`, and the 5 `DB_*` variables in Render, then trigger deploy.
