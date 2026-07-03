# =============================================================
# routes/staff_routes.py
# =============================================================

import logging
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from services import room_service
from config import VALID_STATUSES, ROLE_SECURITY, ROLE_ADMIN
from routes.dashboard_routes import login_required

logger = logging.getLogger(__name__)
staff_bp = Blueprint("staff", __name__)


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get("role") not in roles:
                flash("You do not have permission for this page.", "danger")
                return redirect(url_for("dashboard.dashboard"))
            return f(*args, **kwargs)
        return decorated
    return decorator


@staff_bp.route("/report/fault", methods=["GET", "POST"])
@login_required
def report_fault():
    if request.method == "POST":
        result = room_service.report_fault(
            user_id=session["user_id"],
            room_id=request.form.get("room_id", ""),
        )
        flash(result["message"], "success" if result["success"] else "danger")
        if result["success"]:
            return redirect(url_for("dashboard.dashboard"))
    return render_template("report_fault.html")


@staff_bp.route("/staff/status", methods=["GET", "POST"])
@login_required
@role_required(ROLE_SECURITY, ROLE_ADMIN)
def update_status():
    selected_room_id = request.form.get("room_id", "1") if request.method == "POST" else request.args.get("room_id", "1")

    if request.method == "POST":
        result = room_service.update_room_status(
            user_id=session["user_id"],
            role=session.get("role", ""),
            room_id=request.form.get("room_id", ""),
            new_status=request.form.get("new_status", ""),
        )
        flash(result["message"], "success" if result["success"] else "danger")

    room_result = room_service.get_room_info_for_security(selected_room_id)

    if not room_result["success"]:
        flash(room_result["message"], "warning")

    return render_template(
        "update_status.html",
        statuses=VALID_STATUSES,
        current_room=room_result.get("room"),
        selected_room_id=selected_room_id
    )