# =============================================================
# routes/booking_routes.py
# =============================================================
import os
import logging
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from services import booking_service
from routes.dashboard_routes import login_required

logger = logging.getLogger(__name__)
booking_bp = Blueprint("booking", __name__)


@booking_bp.route("/rooms/search", methods=["GET", "POST"])
@login_required
def search_rooms():
    rooms = []
    search = {}

    if request.method == "POST":
        search = {
            "date":       request.form.get("date",       ""),
            "start_time": request.form.get("start_time", ""),
            "end_time":   request.form.get("end_time",   ""),
            "room_id":    request.form.get("room_id",    "").strip(),
        }

        result = booking_service.search_rooms(
            user_id      = session["user_id"],
            booking_date = search["date"],
            start_time   = search["start_time"],
            end_time     = search["end_time"],
        )

        if result["success"]:
            rooms = result["rooms"]
            if search["room_id"]:
                rid = search["room_id"].strip().upper()
                rooms = [r for r in rooms if str(r.get("room_name", "")).upper() == rid or str(r.get("room_id", "")) == rid]
            if not rooms:
                flash("No rooms available for the selected criteria.", "warning")
        else:
            flash(result["message"], "danger")

    return render_template("search_rooms.html", rooms=rooms, search=search)


@booking_bp.route("/rooms/book", methods=["POST"])
@login_required
def book_room():
    result = booking_service.book_room(
        user_id      = session["user_id"],
        room_id      = request.form.get("room_id",    ""),
        booking_date = request.form.get("date",       ""),
        start_time   = request.form.get("start_time", ""),
        end_time     = request.form.get("end_time",   ""),
    )

    if result["success"]:
        return render_template("booking_confirmed.html",
            booking_token = result["booking_token"],
            qr_url        = result.get("qr_url"),
            room_name     = request.form.get("room_name", request.form.get("room_id")),
            date          = request.form.get("date"),
            start_time    = request.form.get("start_time"),
            end_time      = request.form.get("end_time"),
        )

    flash(result["message"], "danger")
    return redirect(url_for("booking.search_rooms"))


@booking_bp.route("/bookings")
@login_required
def my_bookings():
    result = booking_service.get_my_bookings(session["user_id"])

    if result.get("message"):
        flash(result["message"], "info")

    master_qr_base_url = os.getenv(
        "MASTER_QR_BASE_URL",
        "http://10.132.47.198:5000/static/qrcodes"
    )

    return render_template(
        "my_bookings.html",
        bookings=result.get("bookings", []),
        master_qr_base_url=master_qr_base_url
    )


@booking_bp.route("/bookings/cancel", methods=["POST"])
@login_required
def cancel_booking():
    result = booking_service.cancel_booking(
        booking_id = int(request.form.get("booking_id", 0)),
        user_id    = session["user_id"],
    )
    flash(result["message"], "success" if result["success"] else "danger")
    return redirect(url_for("booking.my_bookings"))


@booking_bp.route("/bookings/checkin", methods=["POST"])
@login_required
def checkin():
    result = booking_service.checkin_room(
        room_id = request.form.get("room_id", ""),
        token   = request.form.get("token", "").strip(),
    )
    flash(result["message"], "success" if result["success"] else "danger")
    return redirect(url_for("booking.my_bookings"))


@booking_bp.route("/bookings/checkout", methods=["POST"])
@login_required
def checkout():
    result = booking_service.checkout_room(
        room_id = request.form.get("room_id", ""),
        user_id = session["user_id"],
    )
    flash(result["message"], "success" if result["success"] else "danger")
    return redirect(url_for("booking.my_bookings"))


@booking_bp.route("/api/bookings")
@login_required
def api_bookings():
    result = booking_service.get_my_bookings(session["user_id"])
    return jsonify(result)
