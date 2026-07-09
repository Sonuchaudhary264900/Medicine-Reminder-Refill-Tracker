"""Adherence % and stock-level calculations used by the dashboard and analytics pages."""
from datetime import timedelta, date as date_cls

from models.dose_log import DoseLog, STATUS_TAKEN, STATUS_MISSED, STATUS_SKIPPED


def adherence_percent(taken, total):
    if total <= 0:
        return 100.0
    return round((taken / total) * 100, 1)


def daily_adherence(member, a_date: date_cls):
    """Adherence % for a single day, counting taken vs. (taken+missed+skipped).
    Pending (not-yet-due) doses aren't counted against the day."""
    medicine_ids = [m.id for m in member.medicines]
    if not medicine_ids:
        return 100.0

    logs = DoseLog.query.filter(
        DoseLog.medicine_id.in_(medicine_ids), DoseLog.scheduled_date == a_date
    ).all()

    resolved = [l for l in logs if l.status in (STATUS_TAKEN, STATUS_MISSED, STATUS_SKIPPED)]
    taken = sum(1 for l in resolved if l.status == STATUS_TAKEN)
    return adherence_percent(taken, len(resolved))


def adherence_series(member, start_date: date_cls, end_date: date_cls):
    """List of {date, percent} dicts for charting, inclusive of both ends."""
    series = []
    current = start_date
    while current <= end_date:
        series.append({"date": current.isoformat(), "percent": daily_adherence(member, current)})
        current += timedelta(days=1)
    return series


def medicine_compliance(medicine, start_date: date_cls, end_date: date_cls):
    """Overall adherence % for one medicine across a date range."""
    logs = DoseLog.query.filter(
        DoseLog.medicine_id == medicine.id,
        DoseLog.scheduled_date >= start_date,
        DoseLog.scheduled_date <= end_date,
    ).all()
    resolved = [l for l in logs if l.status in (STATUS_TAKEN, STATUS_MISSED, STATUS_SKIPPED)]
    taken = sum(1 for l in resolved if l.status == STATUS_TAKEN)
    return adherence_percent(taken, len(resolved))


def stock_status_level(medicine):
    """'red' / 'yellow' / 'green' for progress-bar coloring."""
    if medicine.current_stock <= medicine.low_stock_threshold:
        return "red"
    if medicine.current_stock <= medicine.low_stock_threshold * 2:
        return "yellow"
    return "green"


def stock_percent(medicine, reference_max=None):
    """Percent-full for a progress bar, relative to a sensible reference max."""
    ref = reference_max or max(medicine.low_stock_threshold * 4, medicine.current_stock, 1)
    return min(100, round((medicine.current_stock / ref) * 100))
