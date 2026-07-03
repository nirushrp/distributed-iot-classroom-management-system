# =============================================================
# routes/__init__.py — Register All Flask Blueprints
# =============================================================

from flask import Flask


def register_blueprints(app: Flask) -> None:
    from routes.auth_routes import auth_bp
    from routes.booking_routes import booking_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.staff_routes import staff_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(staff_bp)
