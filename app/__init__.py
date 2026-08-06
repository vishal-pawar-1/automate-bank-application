"""
app/__init__.py
----------------
Application factory. Creates the Flask app, wires up CORS, the
MySQL connection pool, and all blueprints (auth, customer, admin),
plus the routes that render the HTML templates themselves.
"""

from flask import Flask, render_template, session, redirect, url_for
from flask_cors import CORS

from app.config import Config
from app.database import init_pool


def create_app():
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(Config)

    CORS(app, supports_credentials=True, origins=Config.CORS_ORIGINS)

    # Initialise DB pool (retries internally until MySQL is ready)
    init_pool()

    # Register API blueprints
    from app.auth.routes import auth_bp
    from app.customer.routes import customer_bp
    from app.admin.routes import admin_bp

    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(customer_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    # ---------------- Page (HTML) routes ----------------
    @app.route("/")
    def index():
        if session.get("role") == "customer":
            return redirect(url_for("dashboard_page"))
        return redirect(url_for("login_page"))

    @app.route("/login")
    def login_page():
        return render_template("login.html")

    @app.route("/register")
    def register_page():
        return render_template("register.html")

    @app.route("/dashboard")
    def dashboard_page():
        if not session.get("user_id"):
            return redirect(url_for("login_page"))
        return render_template("dashboard.html")

    @app.route("/transfer")
    def transfer_page():
        if not session.get("user_id"):
            return redirect(url_for("login_page"))
        return render_template("transfer.html")

    @app.route("/deposit")
    def deposit_page():
        if not session.get("user_id"):
            return redirect(url_for("login_page"))
        return render_template("deposit.html")

    @app.route("/withdraw")
    def withdraw_page():
        if not session.get("user_id"):
            return redirect(url_for("login_page"))
        return render_template("withdraw.html")

    @app.route("/transactions")
    def transactions_page():
        if not session.get("user_id"):
            return redirect(url_for("login_page"))
        return render_template("transactions.html")

    @app.route("/admin")
    def admin_login_page():
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard_page"))
        return render_template("admin_login.html")

    @app.route("/admin/dashboard")
    def admin_dashboard_page():
        if not session.get("admin_id"):
            return redirect(url_for("admin_login_page"))
        return render_template("admin_dashboard.html")

    # ---------------- Error handlers ----------------
    @app.errorhandler(404)
    def not_found(e):
        return {"success": False, "message": "Resource not found."}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"success": False, "message": "Internal server error."}, 500

    return app
