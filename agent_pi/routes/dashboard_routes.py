import logging
from functools import wraps
from flask import Blueprint, render_template, jsonify, session, redirect, url_for, flash
import socket_client as sc
from mqtt_handlers.fault_handler import get_faults
from mqtt_handlers.alert_handler import get_alerts

logger       = logging.getLogger(__name__)
dashboard_bp = Blueprint("dashboard", __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    total_bookings     = 0
    active_bookings    = 0
    completed_bookings = 0

    try:
        response = sc.get_my_bookings(int(session["user_id"]))
        if response.get("status") == "success":
            bookings           = response.get("bookings", [])
            total_bookings     = len(bookings)
            active_bookings    = len([b for b in bookings if b.get("status") == "active"])
            completed_bookings = len([b for b in bookings if b.get("status") == "completed"])
    except Exception as e:
        logger.error("Dashboard fetch error: %s", e)

    return render_template("dashboard.html",
        total_bookings     = total_bookings,
        active_bookings    = active_bookings,
        completed_bookings = completed_bookings,
        faults             = get_faults(),
        alerts             = get_alerts(),
    )


@dashboard_bp.route("/api/notifications")
@login_required
def api_notifications():
    return jsonify({
        "notifications": [],
        "alerts":        get_alerts(),
        "faults":        get_faults(),
    })
