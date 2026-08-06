"""
app/auth/routes.py
-------------------
Handles customer registration, login, logout, and profile retrieval.
"""

from datetime import datetime, date
import bcrypt
from flask import Blueprint, request, session

from app.database import fetch_one, execute, get_connection
from app.utils import (
    json_response,
    validate_email,
    validate_mobile,
    validate_pan,
    validate_aadhaar,
    validate_strong_password,
    generate_account_number,
    login_required,
)
from app.config import Config

auth_bp = Blueprint("auth", __name__)


def _client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr)


def _log_login(user_type, username, user_id, status):
    execute(
        """INSERT INTO login_logs (user_type, username, user_id, status, ip_address)
           VALUES (%s, %s, %s, %s, %s)""",
        (user_type, username, user_id, status, _client_ip()),
    )


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    required_fields = [
        "full_name", "email", "mobile", "username", "password",
        "address", "dob", "pan_number", "aadhaar_number",
    ]
    missing = [f for f in required_fields if not str(data.get(f, "")).strip()]
    if missing:
        return json_response(False, f"Missing required fields: {', '.join(missing)}", status=400)

    full_name = data["full_name"].strip()
    email = data["email"].strip().lower()
    mobile = data["mobile"].strip()
    username = data["username"].strip()
    password = data["password"]
    address = data["address"].strip()
    dob = data["dob"].strip()
    pan_number = data["pan_number"].strip().upper()
    aadhaar_number = data["aadhaar_number"].strip()

    # ---- Validation ----
    if not validate_email(email):
        return json_response(False, "Invalid email format.", status=400)
    if not validate_mobile(mobile):
        return json_response(False, "Invalid mobile number. Must be 10 digits starting with 6-9.", status=400)
    if not validate_pan(pan_number):
        return json_response(False, "Invalid PAN number format (e.g. ABCDE1234F).", status=400)
    if not validate_aadhaar(aadhaar_number):
        return json_response(False, "Invalid Aadhaar number. Must be 12 digits.", status=400)
    if not validate_strong_password(password):
        return json_response(
            False,
            "Password must be at least 8 characters and include uppercase, "
            "lowercase, a digit, and a special character.",
            status=400,
        )
    try:
        dob_date = datetime.strptime(dob, "%Y-%m-%d").date()
        if dob_date >= date.today():
            raise ValueError
        age = (date.today() - dob_date).days // 365
        if age < 18:
            return json_response(False, "Customer must be at least 18 years old.", status=400)
    except ValueError:
        return json_response(False, "Invalid date of birth. Use YYYY-MM-DD.", status=400)

    # ---- Duplicate checks ----
    if fetch_one("SELECT id FROM users WHERE email = %s", (email,)):
        return json_response(False, "Email is already registered.", status=409)
    if fetch_one("SELECT id FROM users WHERE username = %s", (username,)):
        return json_response(False, "Username is already taken.", status=409)
    if fetch_one("SELECT id FROM users WHERE mobile = %s", (mobile,)):
        return json_response(False, "Mobile number is already registered.", status=409)
    if fetch_one("SELECT id FROM users WHERE pan_number = %s", (pan_number,)):
        return json_response(False, "PAN number is already registered.", status=409)
    if fetch_one("SELECT id FROM users WHERE aadhaar_number = %s", (aadhaar_number,)):
        return json_response(False, "Aadhaar number is already registered.", status=409)

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    account_number = generate_account_number()

    # ---- Create user + account atomically ----
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO users
               (full_name, email, mobile, username, password_hash, address, dob,
                pan_number, aadhaar_number)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (full_name, email, mobile, username, password_hash, address, dob_date,
             pan_number, aadhaar_number),
        )
        user_id = cur.lastrowid

        cur.execute(
            """INSERT INTO accounts (user_id, account_number, balance)
               VALUES (%s, %s, %s)""",
            (user_id, account_number, Config.DEFAULT_OPENING_BALANCE),
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        return json_response(False, "Registration failed. Please try again.", status=500)
    finally:
        conn.close()

    return json_response(
        True,
        "Registration successful. You can now log in.",
        data={"account_number": account_number, "opening_balance": Config.DEFAULT_OPENING_BALANCE},
        status=201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return json_response(False, "Username and password are required.", status=400)

    user = fetch_one(
        """SELECT u.id, u.username, u.password_hash, u.status, u.full_name,
                  a.account_number
           FROM users u JOIN accounts a ON a.user_id = u.id
           WHERE u.username = %s""",
        (username,),
    )

    if not user or not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        _log_login("CUSTOMER", username, user["id"] if user else None, "FAILED")

        # Account-block handling: auto-block after too many recent failed attempts
        if user:
            recent_failures = fetch_one(
                """SELECT COUNT(*) AS c FROM login_logs
                   WHERE username = %s AND status = 'FAILED'
                   AND login_time >= NOW() - INTERVAL 15 MINUTE""",
                (username,),
            )
            if recent_failures and recent_failures["c"] >= Config.MAX_FAILED_LOGIN_ATTEMPTS:
                execute("UPDATE users SET status = 'BLOCKED' WHERE id = %s", (user["id"],))
                return json_response(
                    False,
                    "Too many failed attempts. Account has been blocked. Contact support.",
                    status=403,
                )
        return json_response(False, "Invalid username or password.", status=401)

    if user["status"] == "BLOCKED":
        _log_login("CUSTOMER", username, user["id"], "FAILED")
        return json_response(False, "This account has been blocked. Contact support.", status=403)

    # Successful login
    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = "customer"

    execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user["id"],))
    _log_login("CUSTOMER", username, user["id"], "SUCCESS")

    return json_response(
        True,
        "Login successful.",
        data={
            "full_name": user["full_name"],
            "account_number": user["account_number"],
        },
    )


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return json_response(True, "Logged out successfully.")


@auth_bp.route("/profile", methods=["GET"])
@login_required
def profile():
    user_id = session["user_id"]
    user = fetch_one(
        """SELECT u.id, u.full_name, u.email, u.mobile, u.address, u.dob,
                  u.pan_number, u.aadhaar_number, u.status, u.last_login, u.created_at,
                  a.account_number, a.balance
           FROM users u JOIN accounts a ON a.user_id = u.id
           WHERE u.id = %s""",
        (user_id,),
    )
    if not user:
        return json_response(False, "User not found.", status=404)

    txn_count = fetch_one(
        """SELECT COUNT(*) AS total FROM transactions
           WHERE sender_account = %s OR receiver_account = %s""",
        (user["account_number"], user["account_number"]),
    )

    user["total_transactions"] = txn_count["total"] if txn_count else 0

    # Mask sensitive identifiers before returning to the client
    user["pan_number"] = user["pan_number"][:5] + "XXXX" + user["pan_number"][-1] if user["pan_number"] else None
    user["aadhaar_number"] = "XXXX-XXXX-" + user["aadhaar_number"][-4:] if user["aadhaar_number"] else None

    for key in ("dob", "last_login", "created_at"):
        if user.get(key) is not None:
            user[key] = str(user[key])
    user["balance"] = float(user["balance"])

    return json_response(True, "Profile fetched successfully.", data=user)
