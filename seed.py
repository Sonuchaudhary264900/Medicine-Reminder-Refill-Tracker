"""Populates the database with a demo user, family members, medicines, dose
history, and refill history so the app looks "alive" for a live demo without
manual data entry. Safe to re-run: it wipes and recreates all tables first.

Usage:
    python seed.py
"""
import random
from datetime import date, datetime, timedelta

from app import create_app
from models import db
from models.user import User
from models.family_member import FamilyMember, AVATAR_COLORS
from models.medicine import Medicine
from models.dose_log import DoseLog, STATUS_TAKEN, STATUS_MISSED, STATUS_SKIPPED
from models.refill_history import RefillHistory

random.seed(42)

HISTORY_DAYS = 14  # days of past dose history to generate (not including today)


def build_history(medicine, days=HISTORY_DAYS):
    """Creates realistic taken/missed/skipped DoseLog rows for the past `days`
    days (today is left untouched so the live demo can interact with it)."""
    today = date.today()
    for offset in range(days, 0, -1):
        day = today - timedelta(days=offset)
        if not medicine.is_active_on(day):
            continue
        for t in medicine.times:
            roll = random.random()
            if roll < 0.82:
                status = STATUS_TAKEN
            elif roll < 0.92:
                status = STATUS_MISSED
            else:
                status = STATUS_SKIPPED

            hour, minute = map(int, t.split(":"))
            scheduled_dt = datetime.combine(day, datetime.min.time()).replace(hour=hour, minute=minute)
            taken_at = scheduled_dt + timedelta(minutes=random.randint(-10, 45)) if status == STATUS_TAKEN else None

            db.session.add(
                DoseLog(
                    medicine_id=medicine.id,
                    scheduled_date=day,
                    scheduled_time=t,
                    status=status,
                    taken_at=taken_at,
                )
            )


def seed():
    app = create_app()
    with app.app_context():
        print("Resetting database...")
        db.drop_all()
        db.create_all()

        print("Creating demo user...")
        user = User(username="demo", email="demo@medtracker.local")
        user.set_password("demo1234")
        db.session.add(user)
        db.session.commit()

        print("Creating family members...")
        alex = FamilyMember(
            user_id=user.id, name="Alex Carter", relationship_label="Self",
            date_of_birth=date(1996, 4, 12), avatar_color=AVATAR_COLORS[0],
        )
        margaret = FamilyMember(
            user_id=user.id, name="Margaret Carter", relationship_label="Mother",
            date_of_birth=date(1962, 9, 3), avatar_color=AVATAR_COLORS[1],
        )
        robert = FamilyMember(
            user_id=user.id, name="Robert Carter", relationship_label="Father",
            date_of_birth=date(1958, 1, 21), avatar_color=AVATAR_COLORS[2],
        )
        db.session.add_all([alex, margaret, robert])
        db.session.commit()

        long_ago = date.today() - timedelta(days=60)

        print("Creating medicines...")
        medicines = [
            Medicine(
                family_member_id=alex.id, name="Vitamin D3", dosage="1000 IU", form="Tablet",
                frequency="Once daily", times=["08:00"], start_date=long_ago,
                current_stock=45, low_stock_threshold=10,
                prescribing_doctor=None, notes="Take with breakfast.",
            ),
            Medicine(
                family_member_id=alex.id, name="Cetirizine", dosage="10mg", form="Tablet",
                frequency="Once daily", times=["21:00"], start_date=long_ago,
                current_stock=8, low_stock_threshold=10,
                prescribing_doctor="Dr. Nisha Rao", notes="For seasonal allergies.",
            ),
            Medicine(
                family_member_id=margaret.id, name="Metformin", dosage="500mg", form="Tablet",
                frequency="Twice daily", times=["08:00", "20:00"], start_date=long_ago,
                current_stock=12, low_stock_threshold=15,
                prescribing_doctor="Dr. Sanjay Mehta", notes="Take after meals.",
            ),
            Medicine(
                family_member_id=margaret.id, name="Amlodipine", dosage="5mg", form="Tablet",
                frequency="Once daily", times=["09:00"], start_date=long_ago,
                current_stock=6, low_stock_threshold=10,
                prescribing_doctor="Dr. Sanjay Mehta", notes="For blood pressure.",
            ),
            Medicine(
                family_member_id=robert.id, name="Benadryl Cough Syrup", dosage="10ml", form="Syrup",
                frequency="Thrice daily", times=["08:00", "14:00", "21:00"],
                start_date=date.today() - timedelta(days=10),
                end_date=date.today() + timedelta(days=4),
                current_stock=18, low_stock_threshold=20,
                prescribing_doctor="Dr. Priya Iyer", notes="Shake well before use.",
            ),
            Medicine(
                family_member_id=robert.id, name="Atorvastatin", dosage="10mg", form="Tablet",
                frequency="Once daily", times=["21:00"], start_date=long_ago,
                current_stock=25, low_stock_threshold=10,
                prescribing_doctor="Dr. Priya Iyer", notes="For cholesterol management.",
            ),
        ]
        db.session.add_all(medicines)
        db.session.commit()

        print("Generating dose history...")
        for med in medicines:
            build_history(med)
        db.session.commit()

        print("Generating refill history...")
        refill_events = [
            (medicines[0], 30, long_ago + timedelta(days=5)),
            (medicines[2], 30, long_ago + timedelta(days=10)),
            (medicines[3], 20, long_ago + timedelta(days=20)),
            (medicines[5], 30, long_ago + timedelta(days=15)),
        ]
        for med, qty, when in refill_events:
            db.session.add(
                RefillHistory(
                    medicine_id=med.id,
                    quantity_added=qty,
                    new_stock_level=med.current_stock,
                    refill_date=datetime.combine(when, datetime.min.time().replace(hour=10)),
                )
            )
        db.session.commit()

        print("\nSeed complete.")
        print("  Login with username 'demo', password 'demo1234'")
        print(f"  Family members: {alex.name}, {margaret.name}, {robert.name}")
        print(f"  Medicines: {', '.join(m.name for m in medicines)}")


if __name__ == "__main__":
    seed()
