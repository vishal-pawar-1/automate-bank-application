"""
utils.py
--------
Shared helpers: input validation, secure account-number generation,
auth decorators, and consistent JSON response formatting.
"""

import re
import random
from functools import wraps
from flask import session, jsonify
from app.database import fetch_one

EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
MOBILE_RE = re.compile(r"^[6-9]\d{9}$")  # 10-digit Indian mobile number
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
AADHAAR_RE = re.compile(r"^\d{12}$")
# At least 8 chars, one upper, one lower, one digit, one special char
STRONG_PASSWORD_RE = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]).{8,}$"
)


def json_response(success: bool, message: str, data=None, status: int = 200):
    """Standard response envelope used across every endpoint."""
    payload = {"success": success, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def validate_email(value: str) -> bool:
    return bool(value) and bool(EMAIL_RE.match(value))


def validate_mobile(value: str) -> bool:
    return bool(value) and bool(MOBILE_RE.match(value))


def validate_pan(value: str) -> bool:
    return bool(value) and bool(PAN_RE.match(value.upper()))


def validate_aadhaar(value: str) -> bool:
    return bool(value) and bool(AADHAAR_RE.match(value))


def validate_strong_password(value: str) -> bool:
    return bool(value) and bool(STRONG_PASSWORD_RE.match(value))


def generate_account_number() -> str:
    """
    Generate a unique 12-digit account number.
    Retries until a number not already present in `accounts` is found.
    """
    while True:
        candidate = "".join(str(random.randint(0, 9)) for _ in range(12))
        # Ensure it doesn't start with 0 so it always reads as 12 digits
        if candidate[0] == "0":
            continue
        existing = fetch_one(
            "SELECT id FROM accounts WHERE account_number = %s", (candidate,)
        )
        if not existing:
            return candidate


def login_required(f):
    """Require a logged-in customer session."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user_id") or session.get("role") != "customer":
            return json_response(False, "Authentication required.", status=401)
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    """Require a logged-in admin session."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id") or session.get("role") != "admin":
            return json_response(False, "Admin authentication required.", status=401)
        return f(*args, **kwargs)
    return wrapper
