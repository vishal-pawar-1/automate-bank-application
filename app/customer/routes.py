"""
app/customer/routes.py
-----------------------
Deposit, withdraw, transfer, and transaction-history endpoints.
All balance-changing operations use an explicit SQL transaction with
COMMIT / ROLLBACK to guarantee consistency.
"""

from decimal import Decimal, InvalidOperation
from flask import Blueprint, request, session

from app.database import fetch_one, fetch_all, get_connection
from app.utils import json_response, login_required

customer_bp = Blueprint("customer", __name__)


def _parse_amount(raw):
    """Safely parse an incoming amount into a 2-decimal Decimal, or None."""
    try:
        amount = Decimal(str(raw)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        return None
    if amount <= 0:
        return None
    return amount


def _get_own_account():
    """Fetch the logged-in customer's account row."""
    return fetch_one(
        "SELECT * FROM accounts WHERE user_id = %s", (session["user_id"],)
    )


@customer_bp.route("/deposit", methods=["POST"])
@login_required
def deposit():
    data = request.get_json(silent=True) or {}
    amount = _parse_amount(data.get("amount"))
    if amount is None:
        return json_response(False, "Enter a valid positive amount.", status=400)

    account = _get_own_account()
    if not account:
        return json_response(False, "Account not found.", status=404)

    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        # Lock the row for the duration of this transaction
        cur.execute("SELECT balance FROM accounts WHERE id = %s FOR UPDATE", (account["id"],))
        current = cur.fetchone()
        opening_balance = Decimal(current["balance"])
        closing_balance = opening_balance + amount

        cur.execute(
            "UPDATE accounts SET balance = %s WHERE id = %s",
            (closing_balance, account["id"]),
        )
        cur.execute(
            """INSERT INTO transactions
               (transaction_type, sender_account, receiver_account, amount,
                opening_balance, closing_balance, description)
               VALUES ('DEPOSIT', NULL, %s, %s, %s, %s, %s)""",
            (account["account_number"], amount, opening_balance, closing_balance, "Cash deposit"),
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        return json_response(False, "Deposit failed. Please try again.", status=500)
    finally:
        conn.close()

    return json_response(True, "Deposit successful.", data={"new_balance": float(closing_balance)})


@customer_bp.route("/withdraw", methods=["POST"])
@login_required
def withdraw():
    data = request.get_json(silent=True) or {}
    amount = _parse_amount(data.get("amount"))
    if amount is None:
        return json_response(False, "Enter a valid positive amount.", status=400)

    account = _get_own_account()
    if not account:
        return json_response(False, "Account not found.", status=404)

    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT balance FROM accounts WHERE id = %s FOR UPDATE", (account["id"],))
        current = cur.fetchone()
        opening_balance = Decimal(current["balance"])

        if amount > opening_balance:
            conn.rollback()
            cur.close()
            return json_response(False, "Insufficient balance.", status=400)

        closing_balance = opening_balance - amount
        cur.execute(
            "UPDATE accounts SET balance = %s WHERE id = %s",
            (closing_balance, account["id"]),
        )
        cur.execute(
            """INSERT INTO transactions
               (transaction_type, sender_account, receiver_account, amount,
                opening_balance, closing_balance, description)
               VALUES ('WITHDRAW', %s, NULL, %s, %s, %s, %s)""",
            (account["account_number"], amount, opening_balance, closing_balance, "Cash withdrawal"),
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        return json_response(False, "Withdrawal failed. Please try again.", status=500)
    finally:
        conn.close()

    return json_response(True, "Withdrawal successful.", data={"new_balance": float(closing_balance)})


@customer_bp.route("/transfer", methods=["POST"])
@login_required
def transfer():
    data = request.get_json(silent=True) or {}
    receiver_account_number = str(data.get("receiver_account", "")).strip()
    amount = _parse_amount(data.get("amount"))

    if not receiver_account_number:
        return json_response(False, "Receiver account number is required.", status=400)
    if amount is None:
        return json_response(False, "Enter a valid positive amount.", status=400)

    sender_account = _get_own_account()
    if not sender_account:
        return json_response(False, "Sender account not found.", status=404)

    if sender_account["account_number"] == receiver_account_number:
        return json_response(False, "You cannot transfer money to your own account.", status=400)

    receiver_account = fetch_one(
        "SELECT * FROM accounts WHERE account_number = %s", (receiver_account_number,)
    )
    if not receiver_account:
        return json_response(False, "Receiver account does not exist.", status=404)

    # Reject transfers to blocked receiver accounts
    receiver_user = fetch_one(
        "SELECT status FROM users WHERE id = %s", (receiver_account["user_id"],)
    )
    if receiver_user and receiver_user["status"] == "BLOCKED":
        return json_response(False, "Receiver account is currently blocked.", status=400)

    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)

        # Lock both rows in a consistent order (lowest id first) to avoid deadlocks
        ids_in_order = sorted([sender_account["id"], receiver_account["id"]])
        for acc_id in ids_in_order:
            cur.execute("SELECT id FROM accounts WHERE id = %s FOR UPDATE", (acc_id,))

        cur.execute("SELECT balance FROM accounts WHERE id = %s", (sender_account["id"],))
        sender_opening = Decimal(cur.fetchone()["balance"])

        if amount > sender_opening:
            conn.rollback()
            cur.close()
            return json_response(False, "Insufficient balance.", status=400)

        cur.execute("SELECT balance FROM accounts WHERE id = %s", (receiver_account["id"],))
        receiver_opening = Decimal(cur.fetchone()["balance"])

        sender_closing = sender_opening - amount
        receiver_closing = receiver_opening + amount

        cur.execute("UPDATE accounts SET balance = %s WHERE id = %s",
                    (sender_closing, sender_account["id"]))
        cur.execute("UPDATE accounts SET balance = %s WHERE id = %s",
                    (receiver_closing, receiver_account["id"]))

        # One ledger row records the full picture of the transfer,
        # from the sender's point of view (opening/closing = sender's balances)
        cur.execute(
            """INSERT INTO transactions
               (transaction_type, sender_account, receiver_account, amount,
                opening_balance, closing_balance, description)
               VALUES ('TRANSFER', %s, %s, %s, %s, %s, %s)""",
            (sender_account["account_number"], receiver_account_number, amount,
             sender_opening, sender_closing, "Fund transfer"),
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        return json_response(False, "Transfer failed. Please try again.", status=500)
    finally:
        conn.close()

    return json_response(True, "Transfer successful.", data={"new_balance": float(sender_closing)})


@customer_bp.route("/transactions", methods=["GET"])
@login_required
def transactions():
    account = _get_own_account()
    if not account:
        return json_response(False, "Account not found.", status=404)

    acc_num = account["account_number"]
    from_date = request.args.get("from_date")  # YYYY-MM-DD
    to_date = request.args.get("to_date")

    query = """
        SELECT id, transaction_type, sender_account, receiver_account, amount,
               opening_balance, closing_balance, description, created_at
        FROM transactions
        WHERE (sender_account = %s OR receiver_account = %s)
    """
    params = [acc_num, acc_num]

    if from_date:
        query += " AND DATE(created_at) >= %s"
        params.append(from_date)
    if to_date:
        query += " AND DATE(created_at) <= %s"
        params.append(to_date)

    query += " ORDER BY created_at DESC"

    rows = fetch_all(query, tuple(params))
    for r in rows:
        r["amount"] = float(r["amount"])
        r["opening_balance"] = float(r["opening_balance"])
        r["closing_balance"] = float(r["closing_balance"])
        r["created_at"] = str(r["created_at"])

    return json_response(True, "Transactions fetched.", data=rows)


@customer_bp.route("/dashboard-summary", methods=["GET"])
@login_required
def dashboard_summary():
    """Convenience endpoint bundling everything the dashboard needs in one call."""
    user = fetch_one(
        """SELECT u.full_name, u.status, u.last_login, a.account_number, a.balance
           FROM users u JOIN accounts a ON a.user_id = u.id WHERE u.id = %s""",
        (session["user_id"],),
    )
    if not user:
        return json_response(False, "User not found.", status=404)

    txn_count = fetch_one(
        """SELECT COUNT(*) AS total FROM transactions
           WHERE sender_account = %s OR receiver_account = %s""",
        (user["account_number"], user["account_number"]),
    )
    user["total_transactions"] = txn_count["total"] if txn_count else 0
    user["balance"] = float(user["balance"])
    user["last_login"] = str(user["last_login"]) if user["last_login"] else None

    return json_response(True, "Dashboard summary fetched.", data=user)
