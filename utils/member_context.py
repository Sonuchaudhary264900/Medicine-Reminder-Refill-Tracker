"""Tracks which family member is "active" in the current browser session, so
the dashboard/medicines/refills pages all show the same person's data until
the user switches via the member picker in the nav bar."""
from flask import session

from models.family_member import FamilyMember


def get_active_member(user):
    if not user.family_members:
        return None

    member_id = session.get("active_family_member_id")
    if member_id:
        member = FamilyMember.query.filter_by(id=member_id, user_id=user.id).first()
        if member:
            return member

    # Fall back to the first family member and remember the choice.
    member = user.family_members[0]
    session["active_family_member_id"] = member.id
    return member


def set_active_member(user, member_id):
    member = FamilyMember.query.filter_by(id=member_id, user_id=user.id).first()
    if member:
        session["active_family_member_id"] = member.id
        return member
    return None
