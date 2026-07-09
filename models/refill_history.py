from datetime import datetime, timezone

from models import db


class RefillHistory(db.Model):
    __tablename__ = "refill_history"

    id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.id"), nullable=False)

    refill_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    quantity_added = db.Column(db.Integer, nullable=False)
    new_stock_level = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<RefillHistory med={self.medicine_id} +{self.quantity_added}>"
