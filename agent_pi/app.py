# =============================================================
# app.py — Flask Application Factory
# =============================================================

from flask import Flask
from config import SECRET_KEY
from routes import register_blueprints


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = SECRET_KEY
    register_blueprints(app)
    return app

