# MedTracker — Medicine Reminder & Refill Tracker

A full-stack web app for tracking medicines, doses, and refills for an entire family from one account. Built as a college showcase project with Flask, SQLite, and Tailwind CSS.

## Features

- **Authentication** — signup/login with hashed passwords (Werkzeug), session-based auth via Flask-Login.
- **Family Profiles** — one account, multiple family members (self, parents, grandparents, etc.), each with their own medicine list.
- **Medicine Management (CRUD)** — name, dosage, form, frequency, specific dose times, start/end dates, stock, low-stock threshold, prescribing doctor, notes.
- **Reminder Dashboard** — "Today's Medicines" with Taken / Skip / Snooze actions, doses due within 30 minutes highlighted, doses not actioned within a grace period auto-flagged as Missed, daily adherence % shown live.
- **Refill Tracker** — stock auto-decrements on every "Taken" dose, red/yellow/green stock badges, one-click refill logging with full refill history, estimated days-until-empty.
- **Analytics** — 7/30-day adherence trend (Chart.js line chart), per-medicine compliance % (bar chart), stock-level overview.
- **Optional Email Alerts** — low-stock and daily-summary emails via `smtplib`, no-ops safely if not configured (demo works fully offline).

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Backend | Flask (app-factory + blueprints) | Server-rendered pages keep the demo simple to explain in a viva — no separate API layer to justify. |
| Database | SQLite via Flask-SQLAlchemy | Zero setup, single file, ships with the repo. |
| Auth | Flask-Login + Werkzeug password hashing | Standard, well-documented session auth. |
| Frontend | Jinja2 templates + Tailwind CSS (CDN) + vanilla JS | No build step required. |
| Charts | Chart.js (CDN) | Line + bar charts for adherence/compliance. |
| Icons | Font Awesome (CDN) | Medicine-form and status icons throughout. |

## Project Structure

```
├── app.py                  # Flask app factory + entrypoint
├── config.py                # App configuration
├── seed.py                  # Populates demo data (run this first!)
├── requirements.txt
├── models/                  # SQLAlchemy models
│   ├── user.py
│   ├── family_member.py
│   ├── medicine.py
│   ├── dose_log.py
│   └── refill_history.py
├── routes/                  # Flask blueprints (one per feature area)
│   ├── auth.py
│   ├── dashboard.py
│   ├── medicines.py
│   ├── refills.py
│   ├── analytics.py
│   └── family.py
├── utils/                   # Business logic, kept out of routes
│   ├── dose_scheduler.py    # generates today's dose rows, flags missed doses
│   ├── adherence.py         # adherence %, compliance %, stock-level calcs
│   ├── email_alerts.py      # optional smtplib notifications
│   └── member_context.py    # tracks the "active" family member in session
├── templates/                # Jinja2 templates (Tailwind via CDN)
└── static/css/style.css      # small set of reusable component classes
```

## Database Schema

- **Users** — `id, username, email, password_hash, created_at`
- **FamilyMembers** — `id, user_id → Users, name, relationship_label, date_of_birth, avatar_color`
- **Medicines** — `id, family_member_id → FamilyMembers, name, dosage, form, frequency, times (JSON list), start_date, end_date, current_stock, low_stock_threshold, prescribing_doctor, notes, is_active`
- **DoseLogs** — `id, medicine_id → Medicines, scheduled_date, scheduled_time, status (pending/taken/skipped/missed), taken_at, snoozed_until` — one row per scheduled dose, created lazily when a day is first viewed.
- **RefillHistory** — `id, medicine_id → Medicines, refill_date, quantity_added, new_stock_level, notes`

## Setup & Installation

**Requirements:** Python 3.10+

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with demo data (creates instance/medtracker.db)
python seed.py

# 4. Run the app
python app.py
```

Visit **http://127.0.0.1:5000** and log in with:

- **Username:** `demo`
- **Password:** `demo1234`

The seed script pre-loads 4 family members and 6 medicines (mixed tablets/syrup, varying frequencies, two already below their low-stock threshold) plus 14 days of realistic dose history, so the dashboard, refill alerts, and analytics charts all look populated immediately. Today's doses are left untouched so you can demo marking them Taken/Skipped/Snoozed live.

Re-run `python seed.py` any time to reset to a clean demo state (it drops and recreates all tables).

## Optional: Email Alerts

Email is fully optional — the app works without it. To enable, set these environment variables before running (e.g. a Gmail account with an [App Password](https://myaccount.google.com/apppasswords)):

```bash
set MAIL_USERNAME=youraccount@gmail.com
set MAIL_PASSWORD=your-16-char-app-password
```

`utils/email_alerts.py` sends low-stock alerts and an optional daily summary via `smtplib`; it silently no-ops if these aren't set.

## Error Handling

- Login: invalid username/password shows an inline error, no user enumeration beyond that.
- Signup: rejects duplicate usernames/emails, mismatched passwords, and passwords under 6 characters — all with field-level flash messages.
- Medicine form: validates required fields, valid dates (end ≥ start), non-negative stock/threshold, and at least one dose time for scheduled frequencies.
- All CRUD routes verify the record belongs to the logged-in user's family before allowing access (404 otherwise).
- Custom 404/500 error pages.

## Walkthrough for the Viva

1. **Login** as `demo` / `demo1234` → lands on the Dashboard for the first family member (Alex Carter).
2. **Dashboard** — mark a dose Taken (stock decrements live), Skip another, Snooze a third; note the adherence % update and the low-stock red banner (Margaret Carter has two medicines below threshold).
3. **Switch family member** via the avatar dropdown in the nav bar (top right) to see Margaret's or Robert's schedule.
4. **Medicines** → Add Medicine to show the CRUD form (dynamic dose-time picker), then edit/delete an existing one.
5. **Refills** → shows red/yellow/green stock bars for every active medicine; submit a refill quantity to see the stock and refill log update.
6. **Analytics** → toggle 7-day/30-day range to show the adherence line chart and per-medicine compliance bar chart pulling from the 14 days of seeded dose history.
7. **Family** → add a new family member to show multi-profile support.
