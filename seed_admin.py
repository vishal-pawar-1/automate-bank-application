"""
seed_admin.py
-------------
One-off CLI utility to create (or reset the password of) an admin
account. Run inside the running web container so bcrypt + DB config
are already available:

    docker-compose exec web python seed_admin.py
"""

import getpass
import bcrypt
from app.database import init_pool, fetch_one, execute


def main():
    init_pool()
    username = input("Admin username: ").strip()
    full_name = input("Admin full name [Administrator]: ").strip() or "Administrator"
    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match. Aborting.")
        return
    if len(password) < 8:
        print("Password must be at least 8 characters. Aborting.")
        return

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    existing = fetch_one("SELECT id FROM admins WHERE username = %s", (username,))
    if existing:
        execute(
            "UPDATE admins SET password_hash = %s, full_name = %s WHERE username = %s",
            (password_hash, full_name, username),
        )
        print(f"Existing admin '{username}' password updated.")
    else:
        execute(
            "INSERT INTO admins (username, password_hash, full_name) VALUES (%s, %s, %s)",
            (username, password_hash, full_name),
        )
        print(f"Admin '{username}' created successfully.")


if __name__ == "__main__":
    main()
