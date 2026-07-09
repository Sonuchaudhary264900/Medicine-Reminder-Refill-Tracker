from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models import db
from models.medicine import Medicine
from models.refill_history import RefillHistory
from utils.adherence import stock_status_level, stock_percent

refills_bp = Blueprint("refills", __name__, url_prefix="/refills")


@refills_bp.route("/")
@login_required
def index():
    member_ids = [m.id for m in current_user.family_members]
    medicines = (
        Medicine.query.filter(Medicine.family_member_id.in_(member_ids), Medicine.is_active.is_(True))
        .order_by(Medicine.name.asc())
        .all()
        if member_ids
        else []
    )

    medicine_cards = [
        {
            "medicine": m,
            "level": stock_status_level(m),
            "percent": stock_percent(m),
        }
        for m in medicines
    ]
    low_stock = [c for c in medicine_cards if c["level"] == "red"]

    all_refills = (
        RefillHistory.query.join(Medicine)
        .filter(Medicine.family_member_id.in_(member_ids))
        .order_by(RefillHistory.refill_date.desc())
        .limit(30)
        .all()
        if member_ids
        else []
    )

    return render_template(
        "refills.html",
        medicine_cards=medicine_cards,
        low_stock=low_stock,
        refill_log=all_refills,
    )


@refills_bp.route("/<int:medicine_id>/refill", methods=["POST"])
@login_required
def refill(medicine_id):
    medicine = Medicine.query.get_or_404(medicine_id)
    if medicine.family_member.user_id != current_user.id:
        flash("Medicine not found.", "error")
        return redirect(url_for("refills.index"))

    quantity = request.form.get("quantity", type=int)
    if not quantity or quantity <= 0:
        flash("Enter a valid refill quantity.", "error")
        return redirect(url_for("refills.index"))

    medicine.current_stock += quantity
    db.session.add(
        RefillHistory(
            medicine_id=medicine.id,
            quantity_added=quantity,
            new_stock_level=medicine.current_stock,
        )
    )
    db.session.commit()
    flash(f"Added {quantity} units to {medicine.name}. New stock: {medicine.current_stock}.", "success")
    return redirect(url_for("refills.index"))
