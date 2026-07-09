from datetime import datetime, timezone

from models import db

STATUS_PENDING = "pending"
STATUS_TAKEN = "taken"
STATUS_SKIPPED = "skipped"
STATUS_MISSED = "missed"


class DoseLog(db.Model):
    """One row per scheduled dose (medicine x date x time)."""

    __tablename__ = "dose_logs"
    __table_args__ = (
        db.UniqueConstraint(
            "medicine_id", "scheduled_date", "scheduled_time", name="uq_dose_slot"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.id"), nullable=False)

    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    scheduled_time = db.Column(db.String(5), nullable=False)  # "HH:MM"
    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING)

    taken_at = db.Column(db.DateTime, nullable=True)
    snoozed_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def scheduled_datetime(self):
        hour, minute = map(int, self.scheduled_time.split(":"))
        return datetime.combine(self.scheduled_date, datetime.min.time()).replace(
            hour=hour, minute=minute
        )

    def __repr__(self):
        return f"<DoseLog med={self.medicine_id} {self.scheduled_date} {self.scheduled_time} {self.status}>"
