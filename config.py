import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "instance", "medtracker.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Missed dose: if a scheduled dose isn't marked taken/skipped within this
    # many hours of its scheduled time, the scheduler flags it as "missed".
    MISSED_DOSE_GRACE_HOURS = 3

    # A dose is highlighted as "upcoming" on the dashboard within this window.
    UPCOMING_DOSE_WINDOW_MINUTES = 30

    # Optional email alerts (smtplib). Leave MAIL_USERNAME blank to disable.
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_SENDER_NAME = os.environ.get("MAIL_SENDER_NAME", "MedTracker")
