"""
app/admin/routes.py
--------------------
Admin authentication and back-office management endpoints:
list/search/block/unblock/delete users, view all transactions,
and dashboard statistics.
"""

import bcrypt
from flask import Blueprint, request, session

from app.database import fetch_one, fetch_all, execute
from app.utils import json_response, admin_required

admin_bp = Blueprint("admin", __name__)


def _client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr)


@admin_bp.route("/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return json_response(False, "Username and password are required.", status=400)

    admin = fetch_one("SELECT * FROM admins WHERE username = %s", (username,))

    if not admin or not bcrypt.checkpw(password.encode("utf-8"), admin["password_hash"].encode("utf-8")):
        execute(
            """INSERT INTO login_logs (user_type, username, user_id, status, ip_address)
               VALUES ('ADMIN', %s, %s, 'FAILED', %s)""",
            (username, admin["id"] if admin else None, _client_ip()),
        )
        return json_response(False, "Invalid admin credentials.", status=401)

    session.clear()
    session.permanent = True
    session["admin_id"] = admin["id"]
    session["admin_username"] = admin["username"]
    session["role"] = "admin"

    execute(
        """INSERT INTO login_logs (user_type, username, user_id, status, ip_address)
           VALUES ('ADMIN', %s, %s, 'SUCCESS', %s)""",
        (username, admin["id"], _client_ip()),
    )

    return json_response(True, "Admin login successful.", data={"full_name": admin["full_name"]})


@admin_bp.route("/logout", methods=["POST"])
@admin_required
def admin_logout():
    session.clear()
    return json_response(True, "Admin logged out.")


@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        rows = fetch_all(
            """SELECT u.id, u.full_name, u.email, u.mobile, u.username, u.status,
                      u.last_login, a.account_number, a.balance
               FROM users u JOIN accounts a ON a.user_id = u.id
               WHERE u.full_name LIKE %s OR u.email LIKE %s OR u.username LIKE %s
                     OR a.account_number LIKE %s
               ORDER BY u.id DESC""",
            (like, like, like, like),
        )
    else:
        rows = fetch_all(
            """SELECT u.id, u.full_name, u.email, u.mobile, u.username, u.status,
                      u.last_login, a.account_number, a.balance
               FROM users u JOIN accounts a ON a.user_id = u.id
               ORDER BY u.id DESC"""
        )

    for r in rows:
        r["balance"] = float(r["balance"])
        r["last_login"] = str(r["last_login"]) if r["last_login"] else None

    return json_response(True, "Users fetched.", data=rows)


@admin_bp.route("/user/<int:user_id>/block", methods=["PUT"])
@admin_required
def block_user(user_id):
    user = fetch_one("SELECT id FROM users WHERE id = %s", (user_id,))
    if not user:
        return json_response(False, "User not found.", status=404)
    execute("UPDATE users SET status = 'BLOCKED' WHERE id = %s", (user_id,))
    return json_response(True, "User blocked successfully.")


@admin_bp.route("/user/<int:user_id>/unblock", methods=["PUT"])
@admin_required
def unblock_user(user_id):
    user = fetch_one("SELECT id FROM users WHERE id = %s", (user_id,))
    if not user:
        return json_response(False, "User not found.", status=404)
    execute("UPDATE users SET status = 'ACTIVE' WHERE id = %s", (user_id,))
    return json_response(True, "User unblocked successfully.")


@admin_bp.route("/user/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):
    user = fetch_one("SELECT id FROM users WHERE id = %s", (user_id,))
    if not user:
        return json_response(False, "User not found.", status=404)
    # ON DELETE CASCADE on accounts.user_id removes the linked account too.
    execute("DELETE FROM users WHERE id = %s", (user_id,))
    return json_response(True, "User deleted successfully.")


@admin_bp.route("/transactions", methods=["GET"])
@admin_required
def all_transactions():
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    txn_type = request.args.get("type")

    query = "SELECT * FROM transactions WHERE 1=1"
    params = []
    if from_date:
        query += " AND DATE(created_at) >= %s"
        params.append(from_date)
    if to_date:
        query += " AND DATE(created_at) <= %s"
        params.append(to_date)
    if txn_type in ("DEPOSIT", "WITHDRAW", "TRANSFER"):
        query += " AND transaction_type = %s"
        params.append(txn_type)

    query += " ORDER BY created_at DESC"
    rows = fetch_all(query, tuple(params))

    for r in rows:
        r["amount"] = float(r["amount"])
        r["opening_balance"] = float(r["opening_balance"])
        r["closing_balance"] = float(r["closing_balance"])
        r["created_at"] = str(r["created_at"])

    return json_response(True, "Transactions fetched.", data=rows)


@admin_bp.route("/stats", methods=["GET"])
@admin_required
def dashboard_stats():
    total_customers = fetch_one("SELECT COUNT(*) AS c FROM users")["c"]
    total_active = fetch_one("SELECT COUNT(*) AS c FROM users WHERE status='ACTIVE'")["c"]
    total_blocked = fetch_one("SELECT COUNT(*) AS c FROM users WHERE status='BLOCKED'")["c"]
    total_transactions = fetch_one("SELECT COUNT(*) AS c FROM transactions")["c"]

    total_deposits = fetch_one(
        "SELECT COALESCE(SUM(amount),0) AS s, COUNT(*) AS c FROM transactions WHERE transaction_type='DEPOSIT'"
    )
    total_withdrawals = fetch_one(
        "SELECT COALESCE(SUM(amount),0) AS s, COUNT(*) AS c FROM transactions WHERE transaction_type='WITHDRAW'"
    )
    total_transfers = fetch_one(
        "SELECT COALESCE(SUM(amount),0) AS s, COUNT(*) AS c FROM transactions WHERE transaction_type='TRANSFER'"
    )
    total_bank_balance = fetch_one("SELECT COALESCE(SUM(balance),0) AS s FROM accounts")

    return json_response(True, "Stats fetched.", data={
        "total_customers": total_customers,
        "active_customers": total_active,
        "blocked_customers": total_blocked,
        "total_transactions": total_transactions,
        "total_deposits_amount": float(total_deposits["s"]),
        "total_deposits_count": total_deposits["c"],
        "total_withdrawals_amount": float(total_withdrawals["s"]),
        "total_withdrawals_count": total_withdrawals["c"],
        "total_transfers_amount": float(total_transfers["s"]),
        "total_transfers_count": total_transfers["c"],
        "total_bank_balance": float(total_bank_balance["s"]),
    })
