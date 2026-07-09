from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models import db
from models.family_member import FamilyMember, AVATAR_COLORS
from utils.member_context import set_active_member

family_bp = Blueprint("family", __name__, url_prefix="/family")


@family_bp.route("/")
@login_required
def index():
    members = current_user.family_members
    return render_template("family.html", members=members)


@family_bp.route("/add", methods=["POST"])
@login_required
def add():
    name = request.form.get("name", "").strip()
    relationship_label = request.form.get("relationship_label", "Self").strip() or "Self"
    dob_raw = request.form.get("date_of_birth", "").strip()

    if not name:
        flash("Name is required.", "error")
        return redirect(url_for("family.index"))

    dob = None
    if dob_raw:
        try:
            dob = datetime.strptime(dob_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date of birth.", "error")
            return redirect(url_for("family.index"))

    color = AVATAR_COLORS[len(current_user.family_members) % len(AVATAR_COLORS)]
    member = FamilyMember(
        user_id=current_user.id,
        name=name,
        relationship_label=relationship_label,
        date_of_birth=dob,
        avatar_color=color,
    )
    db.session.add(member)
    db.session.commit()
    flash(f"{name} added to your family.", "success")
    return redirect(url_for("family.index"))


@family_bp.route("/<int:member_id>/delete", methods=["POST"])
@login_required
def delete(member_id):
    member = FamilyMember.query.filter_by(id=member_id, user_id=current_user.id).first_or_404()
    name = member.name
    db.session.delete(member)
    db.session.commit()
    flash(f"{name} removed.", "success")
    return redirect(url_for("family.index"))


@family_bp.route("/switch/<int:member_id>", methods=["POST"])
@login_required
def switch(member_id):
    member = set_active_member(current_user, member_id)
    if not member:
        flash("Family member not found.", "error")
    next_url = request.form.get("next") or url_for("dashboard.index")
    return redirect(next_url)
