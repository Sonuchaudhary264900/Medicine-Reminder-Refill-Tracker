"""Generates DoseLog rows from a Medicine's schedule and flags missed doses.

DoseLog rows are created lazily ("just in time") rather than pre-generated far
into the future, so editing a medicine's schedule never leaves orphaned rows.
"""
from datetime import datetime, timedelta, date as date_cls

from flask import current_app

from models import db
from models.dose_log import DoseLog, STATUS_PENDING, STATUS_MISSED


def ensure_dose_logs_for_medicine(medicine, a_date: date_cls):
    """Create pending DoseLog rows for `medicine` on `a_date` if missing."""
    if not medicine.is_active or not medicine.is_active_on(a_date):
        return

    existing_times = {
        log.scheduled_time
        for log in DoseLog.query.filter_by(medicine_id=medicine.id, scheduled_date=a_date).all()
    }
    for t in medicine.times:
        if t not in existing_times:
            db.session.add(
                DoseLog(
                    medicine_id=medicine.id,
                    scheduled_date=a_date,
                    scheduled_time=t,
                    status=STATUS_PENDING,
                )
            )
    db.session.commit()


def ensure_dose_logs_for_family_member(member, a_date: date_cls):
    for medicine in member.medicines:
        ensure_dose_logs_for_medicine(medicine, a_date)


def flag_missed_doses(family_member=None):
    """Mark pending doses as missed once they're past the grace period.

    If `family_member` is given, only that member's medicines are scanned;
    otherwise all pending doses in the system are checked.
    """
    grace_hours = current_app.config["MISSED_DOSE_GRACE_HOURS"]
    cutoff = datetime.now() - timedelta(hours=grace_hours)

    query = DoseLog.query.filter(DoseLog.status == STATUS_PENDING)
    if family_member is not None:
        medicine_ids = [m.id for m in family_member.medicines]
        query = query.filter(DoseLog.medicine_id.in_(medicine_ids))

    changed = False
    for log in query.all():
        if log.scheduled_datetime < cutoff:
            log.status = STATUS_MISSED
            changed = True
    if changed:
        db.session.commit()


def get_doses_for_date(member, a_date: date_cls):
    """Ensure logs exist + missed doses are flagged, then return today's doses
    for `member` ordered by scheduled time, each with medicine eager-loaded."""
    ensure_dose_logs_for_family_member(member, a_date)
    flag_missed_doses(member)

    medicine_ids = [m.id for m in member.medicines]
    if not medicine_ids:
        return []

    logs = (
        DoseLog.query.filter(
            DoseLog.medicine_id.in_(medicine_ids), DoseLog.scheduled_date == a_date
        )
        .order_by(DoseLog.scheduled_time.asc())
        .all()
    )
    return logs
