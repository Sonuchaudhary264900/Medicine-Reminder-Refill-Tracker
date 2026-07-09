from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash, abort
from flask_login import login_required, current_user

from models import db
from models.medicine import Medicine, FORM_CHOICES, FREQUENCY_CHOICES
from models.family_member import FamilyMember
from models.dose_log import DoseLog, STATUS_TAKEN
from utils.adherence import medicine_compliance
from datetime import date, timedelta

medicines_bp = Blueprint("medicines", __name__, url_prefix="/medicines")

FREQUENCY_TIME_DEFAULTS = {
    "Once daily": 1,
    "Twice daily": 2,
    "Thrice daily": 3,
    "As needed": 0,
}


def _user_family_members():
    return current_user.family_members


def _owned_medicine_or_404(medicine_id):
    medicine = Medicine.query.get_or_404(medicine_id)
    if medicine.family_member.user_id != current_user.id:
        abort(404)
    return medicine


def _parse_medicine_form(form):
    """Extracts and validates medicine fields from a submitted form.
    Returns (data_dict, errors_list)."""
    errors = []

    family_member_id = form.get("family_member_id", type=int)
    name = form.get("name", "").strip()
    dosage = form.get("dosage", "").strip()
    med_form = form.get("form", "Tablet")
    frequency = form.get("frequency", "Once daily")
    start_date_raw = form.get("start_date", "").strip()
    end_date_raw = form.get("end_date", "").strip()
    current_stock = form.get("current_stock", type=int)
    low_stock_threshold = form.get("low_stock_threshold", type=int)
    prescribing_doctor = form.get("prescribing_doctor", "").strip() or None
    notes = form.get("notes", "").strip() or None

    times = [t for t in form.getlist("times[]") if t]

    member = FamilyMember.query.filter_by(id=family_member_id, user_id=current_user.id).first()
    if member is None:
        errors.append("Please select a valid family member.")
    if not name:
        errors.append("Medicine name is required.")
    if not dosage:
        errors.append("Dosage is required.")
    if med_form not in FORM_CHOICES:
        errors.append("Invalid medicine form.")
    if frequency not in FREQUENCY_CHOICES:
        errors.append("Invalid frequency.")
    if not start_date_raw:
        errors.append("Start date is required.")
    if current_stock is None or current_stock < 0:
        errors.append("Current stock must be a non-negative number.")
    if low_stock_threshold is None or low_stock_threshold < 0:
        errors.append("Low-stock threshold must be a non-negative number.")
    if frequency != "As needed" and not times:
        errors.append("Please specify at least one dose time.")

    start_date = end_date = None
    if start_date_raw:
        try:
            start_date = datetime.strptime(start_date_raw, "%Y-%m-%d").date()
        except ValueError:
            errors.append("Invalid start date.")
    if end_date_raw:
        try:
            end_date = datetime.strptime(end_date_raw, "%Y-%m-%d").date()
        except ValueError:
            errors.append("Invalid end date.")
    if start_date and end_date and end_date < start_date:
        errors.append("End date cannot be before start date.")

    data = {
        "family_member_id": family_member_id,
        "name": name,
        "dosage": dosage,
        "form": med_form,
        "frequency": frequency,
        "times": sorted(times),
        "start_date": start_date,
        "end_date": end_date,
        "current_stock": current_stock,
        "low_stock_threshold": low_stock_threshold,
        "prescribing_doctor": prescribing_doctor,
        "notes": notes,
    }
    return data, errors


@medicines_bp.route("/")
@login_required
def index():
    members = _user_family_members()
    member_ids = [m.id for m in members]
    medicines = (
        Medicine.query.filter(Medicine.family_member_id.in_(member_ids))
        .order_by(Medicine.is_active.desc(), Medicine.name.asc())
        .all()
        if member_ids
        else []
    )
    return render_template("medicines/list.html", medicines=medicines)


@medicines_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    members = _user_family_members()
    if not members:
        flash("Add a family member before adding medicines.", "error")
        return redirect(url_for("family.index"))

    if request.method == "POST":
        data, errors = _parse_medicine_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "medicines/form.html",
                members=members,
                form_choices=FORM_CHOICES,
                frequency_choices=FREQUENCY_CHOICES,
                medicine=None,
                form_data=request.form,
            )

        medicine = Medicine(**data)
        db.session.add(medicine)
        db.session.commit()
        flash(f"{medicine.name} added.", "success")
        return redirect(url_for("medicines.index"))

    return render_template(
        "medicines/form.html",
        members=members,
        form_choices=FORM_CHOICES,
        frequency_choices=FREQUENCY_CHOICES,
        medicine=None,
        form_data=None,
    )


@medicines_bp.route("/<int:medicine_id>/edit", methods=["GET", "POST"])
@login_required
def edit(medicine_id):
    medicine = _owned_medicine_or_404(medicine_id)
    members = _user_family_members()

    if request.method == "POST":
        data, errors = _parse_medicine_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "medicines/form.html",
                members=members,
                form_choices=FORM_CHOICES,
                frequency_choices=FREQUENCY_CHOICES,
                medicine=medicine,
                form_data=request.form,
            )

        for key, value in data.items():
            setattr(medicine, key, value)
        db.session.commit()
        flash(f"{medicine.name} updated.", "success")
        return redirect(url_for("medicines.index"))

    return render_template(
        "medicines/form.html",
        members=members,
        form_choices=FORM_CHOICES,
        frequency_choices=FREQUENCY_CHOICES,
        medicine=medicine,
        form_data=None,
    )


@medicines_bp.route("/<int:medicine_id>/delete", methods=["POST"])
@login_required
def delete(medicine_id):
    medicine = _owned_medicine_or_404(medicine_id)
    name = medicine.name
    db.session.delete(medicine)
    db.session.commit()
    flash(f"{name} deleted.", "success")
    return redirect(url_for("medicines.index"))


@medicines_bp.route("/<int:medicine_id>")
@login_required
def detail(medicine_id):
    medicine = _owned_medicine_or_404(medicine_id)

    end = date.today()
    start = end - timedelta(days=29)
    logs = (
        DoseLog.query.filter(
            DoseLog.medicine_id == medicine.id,
            DoseLog.scheduled_date >= start,
            DoseLog.scheduled_date <= end,
        )
        .order_by(DoseLog.scheduled_date.desc(), DoseLog.scheduled_time.desc())
        .all()
    )
    compliance = medicine_compliance(medicine, start, end)

    return render_template(
        "medicines/detail.html",
        medicine=medicine,
        logs=logs,
        compliance=compliance,
        refill_history=sorted(medicine.refill_history, key=lambda r: r.refill_date, reverse=True),
    )
