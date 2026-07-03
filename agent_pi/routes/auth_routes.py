# =============================================================
# routes/auth_routes.py
# =============================================================

import logging
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from services import auth_service
from mqtt_handlers.fault_handler import set_role

logger = logging.getLogger(__name__)
auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard.dashboard"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        result = auth_service.register(
            full_name=request.form.get("full_name", ""),
            email=request.form.get("email", ""),
            password=request.form.get("password", ""),
            student_staff_id=request.form.get("student_id", ""),
        )
        flash(result["message"], "success" if result["success"] else "danger")
        if result["success"]:
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        result = auth_service.login(
            email=request.form.get("email", ""),
            password=request.form.get("password", ""),
        )
        if result["success"]:
            session["user_id"] = result["user_id"]
            session["full_name"] = result["full_name"]
            session["role"] = result["role"]
            session["email"] = result["email"]
            set_role(result["role"])
            flash(f"Welcome, {result['full_name']}!", "success")
            return redirect(url_for("dashboard.dashboard"))
        flash(result["message"], "danger")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
