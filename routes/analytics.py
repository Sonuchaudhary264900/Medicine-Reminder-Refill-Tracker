from datetime import date, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from utils.member_context import get_active_member
from utils.adherence import adherence_series, medicine_compliance, stock_status_level, stock_percent

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@analytics_bp.route("/")
@login_required
def index():
    member = get_active_member(current_user)
    if member is None:
        flash("Add a family member to get started.", "info")
        return redirect(url_for("family.index"))

    range_choice = request.args.get("range", "week")
    days = 30 if range_choice == "month" else 7
    end = date.today()
    start = end - timedelta(days=days - 1)

    series = adherence_series(member, start, end)

    active_medicines = [m for m in member.medicines if m.is_active]
    medicine_stats = [
        {
            "medicine": m,
            "compliance": medicine_compliance(m, start, end),
            "level": stock_status_level(m),
            "percent": stock_percent(m),
        }
        for m in active_medicines
    ]

    overall_compliance = (
        round(sum(s["compliance"] for s in medicine_stats) / len(medicine_stats), 1)
        if medicine_stats
        else 100.0
    )

    return render_template(
        "analytics.html",
        member=member,
        series=series,
        medicine_stats=medicine_stats,
        overall_compliance=overall_compliance,
        range_choice=range_choice,
    )
