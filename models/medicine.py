from datetime import datetime, timezone

from models import db

FORM_CHOICES = ["Tablet", "Syrup", "Capsule", "Injection", "Drops", "Ointment", "Other"]
FREQUENCY_CHOICES = ["Once daily", "Twice daily", "Thrice daily", "As needed"]


class Medicine(db.Model):
    __tablename__ = "medicines"

    id = db.Column(db.Integer, primary_key=True)
    family_member_id = db.Column(db.Integer, db.ForeignKey("family_members.id"), nullable=False)

    name = db.Column(db.String(120), nullable=False)
    dosage = db.Column(db.String(50), nullable=False)  # e.g. "500mg"
    form = db.Column(db.String(30), nullable=False, default="Tablet")
    frequency = db.Column(db.String(30), nullable=False, default="Once daily")
    # Scheduled clock times for each dose, e.g. ["08:00", "14:00", "21:00"]
    times = db.Column(db.JSON, nullable=False, default=list)

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=True)  # NULL = ongoing prescription

    current_stock = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=False, default=5)

    prescribing_doctor = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    dose_logs = db.relationship(
        "DoseLog", backref="medicine", cascade="all, delete-orphan", lazy=True
    )
    refill_history = db.relationship(
        "RefillHistory", backref="medicine", cascade="all, delete-orphan", lazy=True
    )

    @property
    def is_low_stock(self):
        return self.current_stock <= self.low_stock_threshold

    @property
    def doses_per_day(self):
        return len(self.times) if self.times else 0

    @property
    def days_until_refill_needed(self):
        """Estimated days left before stock hits zero, based on doses/day."""
        per_day = self.doses_per_day
        if per_day <= 0:
            return None
        return self.current_stock // per_day

    def is_active_on(self, a_date):
        if a_date < self.start_date:
            return False
        if self.end_date and a_date > self.end_date:
            return False
        return True

    def __repr__(self):
        return f"<Medicine {self.name} ({self.dosage})>"
