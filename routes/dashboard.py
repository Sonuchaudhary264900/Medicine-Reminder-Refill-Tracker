from datetime import datetime, timedelta, date

from flask import Blueprint, render_template, redirect, url_for, flash, current_app, abort
from flask_login import login_required, current_user

from models import db
from models.dose_log import DoseLog, STATUS_PENDING, STATUS_TAKEN, STATUS_SKIPPED, STATUS_MISSED
from utils.member_context import get_active_member
from utils.dose_scheduler import get_doses_for_date
from utils.adherence import daily_adherence

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    member = get_active_member(current_user)
    if member is None:
        flash("Add a family member to get started.", "info")
        return redirect(url_for("family.index"))

    today = date.today()
    doses = get_doses_for_date(member, today)

    now = datetime.now()
    upcoming_window = timedelta(minutes=current_app.config["UPCOMING_DOSE_WINDOW_MINUTES"])

    dose_rows = []
    for log in doses:
        scheduled_dt = log.scheduled_datetime
        is_upcoming = (
            log.status == STATUS_PENDING
            and now <= scheduled_dt <= now + upcoming_window
        )
        is_snoozed = bool(log.snoozed_until and log.snoozed_until > now)
        dose_rows.append(
            {
                "log": log,
                "medicine": log.medicine,
                "is_upcoming": is_upcoming,
                "is_snoozed": is_snoozed,
            }
        )

    low_stock_medicines = [m for m in member.medicines if m.is_active and m.is_low_stock]
    adherence_pct = daily_adherence(member, today)

    taken_count = sum(1 for d in doses if d.status == STATUS_TAKEN)
    total_resolved = sum(1 for d in doses if d.status in (STATUS_TAKEN, STATUS_SKIPPED, STATUS_MISSED))

    return render_template(
        "dashboard.html",
        member=member,
        dose_rows=dose_rows,
        low_stock_medicines=low_stock_medicines,
        adherence_pct=adherence_pct,
        taken_count=taken_count,
        total_resolved=total_resolved,
        total_doses=len(doses),
        today=today,
    )


@dashboard_bp.route("/dose/<int:log_id>/take", methods=["POST"])
@login_required
def mark_taken(log_id):
    log = _owned_log_or_404(log_id)
    log.status = STATUS_TAKEN
    log.taken_at = datetime.now()
    log.snoozed_until = None

    medicine = log.medicine
    if medicine.current_stock > 0:
        medicine.current_stock -= 1

    db.session.commit()

    if medicine.is_low_stock:
        flash(f"{medicine.name} is running low ({medicine.current_stock} left). Refill needed soon.", "warning")
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/dose/<int:log_id>/skip", methods=["POST"])
@login_required
def mark_skipped(log_id):
    log = _owned_log_or_404(log_id)
    log.status = STATUS_SKIPPED
    log.snoozed_until = None
    db.session.commit()
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/dose/<int:log_id>/snooze", methods=["POST"])
@login_required
def snooze(log_id):
    log = _owned_log_or_404(log_id)
    log.snoozed_until = datetime.now() + timedelta(minutes=15)
    db.session.commit()
    flash("Reminder snoozed for 15 minutes.", "info")
    return redirect(url_for("dashboard.index"))


def _owned_log_or_404(log_id):
    """Fetch a DoseLog, ensuring it belongs to one of the current user's family members."""
    log = DoseLog.query.get_or_404(log_id)
    member = log.medicine.family_member
    if member.user_id != current_user.id:
        abort(404)
    return log
