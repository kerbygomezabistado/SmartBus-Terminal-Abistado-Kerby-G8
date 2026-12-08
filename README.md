[SmartBus-Terminal-Abistado-Kerby-G8-PD2.pdf](https://github.com/user-attachments/files/35693004/SmartBus-Terminal-Abistado-Kerby-G8-PD2.pdf)
# SmartBus Terminal – Trip & Bus Scheduling System (PD3 Hardened)

## Core Feature: Trip & Bus Scheduling (F-08)
SmartBus Terminal is a web-based transit terminal management and boarding system built with Django and Supabase (PostgreSQL).
- **Terminal Managers** can create, view, update, and delete scheduled trips, configure terminals, routes, official fares, and 40-seat buses (`F-09`), and monitor seat capacity freezes (`BR-01` / `BR-03`) and double-booking prevention (`BR-21`).
- **Bus Drivers / Operators** can view only their assigned trips and update live trip statuses (`Scheduled` → `Boarding` → `Departed`).

## Hardening Highlights (Project Development 3)
- **Security & Access Control:** `@login_required` on all endpoints, strict role enforcement (`BR-09`), driver ownership verification (`403 Forbidden` on unauthorized trip IDs), CSRF protection on all `POST` forms, and `SECRET_KEY` / `DEBUG` / `ALLOWED_HOSTS` controlled via `.env`.
- **Validation & Error Handling:** Server-side enforcement of business rules (`BR-01`, `BR-08`, `BR-20`, `BR-21`, `BR-22`, `BR-23`), past-departure prevention, and custom `404.html` and `500.html` templates.
- **Data Integrity:** `MinValueValidator`/`MaxValueValidator`, database-level `UniqueConstraint`s for bus and driver schedules, `PROTECT` foreign keys, `select_related` query optimization, and `transaction.atomic()` wrappers.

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
4. **Configure environment variables:** Create a `.env` file in the root folder with `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, and your PostgreSQL/Supabase credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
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
