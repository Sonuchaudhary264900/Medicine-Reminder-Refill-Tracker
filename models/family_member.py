from datetime import datetime, timezone

from models import db

# Cycled through for family member avatar initials on the UI.
AVATAR_COLORS = ["#3B82F6", "#10B981", "#F59E0B", "#8B5CF6", "#EF4444", "#06B6D4"]


class FamilyMember(db.Model):
    __tablename__ = "family_members"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    relationship_label = db.Column(db.String(50), nullable=False, default="Self")
    date_of_birth = db.Column(db.Date, nullable=True)
    avatar_color = db.Column(db.String(7), nullable=False, default="#3B82F6")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    medicines = db.relationship(
        "Medicine", backref="family_member", cascade="all, delete-orphan", lazy=True
    )

    @property
    def initials(self):
        parts = self.name.strip().split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.name[:2].upper() if self.name else "?"

    def __repr__(self):
        return f"<FamilyMember {self.name}>"
