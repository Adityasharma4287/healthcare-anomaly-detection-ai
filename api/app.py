"""
api/app.py
Flask application factory with authentication and session management.
"""

import os
import sys
import logging
from flask import Flask, render_template, redirect, url_for, session, request, flash
from flask_cors import CORS
from dotenv import load_dotenv
from functools import wraps

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

# ─── In-memory user store (replace with DB in production) ─────────────────────
USERS = {
    "admin":  {"password": "admin123", "role": "admin",  "name": "Dr. Admin",    "avatar": "A"},
    "doctor": {"password": "doc2024",  "role": "doctor", "name": "Dr. Smith",     "avatar": "S"},
    "nurse":  {"password": "nurse123", "role": "nurse",  "name": "Nurse Johnson", "avatar": "J"},
}


def login_required(f):
    """Decorator to require login for protected routes."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def create_app() -> Flask:
    """Application factory."""
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "..", "dashboard", "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "..", "dashboard", "static"),
    )

    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "medisense-dev-secret-key-2024")
    app.config["JSON_SORT_KEYS"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = 86400  # 24h

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # ── Register API blueprint ──────────────────────────────────────────────
    from api.routes import api_bp
    app.register_blueprint(api_bp)

    # ── Auth routes ────────────────────────────────────────────────────────
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user" in session:
            return redirect(url_for("dashboard"))
        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            role_sel = request.form.get("role", "")
            remember = request.form.get("remember") == "on"
            user = USERS.get(username)
            if user and user["password"] == password:
                session.permanent = remember
                session["user"] = username
                session["role"] = user["role"]
                session["name"] = user["name"]
                session["avatar"] = user["avatar"]
                logger.info(f"User '{username}' logged in as {user['role']}")
                return redirect(url_for("dashboard"))
            else:
                error = "Invalid username or password. Please try again."
                logger.warning(f"Failed login attempt for '{username}'")
        return render_template("login.html", error=error)

    @app.route("/logout")
    def logout():
        user = session.get("user", "unknown")
        session.clear()
        logger.info(f"User '{user}' logged out")
        return redirect(url_for("login"))

    # ── Dashboard route (protected) ────────────────────────────────────────
    @app.route("/")
    @login_required
    def dashboard():
        user_info = {
            "username": session.get("user"),
            "role": session.get("role"),
            "name": session.get("name"),
            "avatar": session.get("avatar"),
        }
        return render_template("index.html", user=user_info)

    # ── Profile route ──────────────────────────────────────────────────────
    @app.route("/profile")
    @login_required
    def profile():
        return redirect(url_for("dashboard"))

    @app.errorhandler(404)
    def not_found(e):
        return {"error": "Not found"}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"error": "Internal server error"}, 500

    logger.info("Flask application created with authentication.")
    return app


if __name__ == "__main__":
    app = create_app()
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    logger.info(f"Starting Flask server on {host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)
