"""
database.py
-----------
Thin wrapper around mysql-connector-python's connection pool.
No ORM is used per project requirements - all SQL is written by hand
using parameterised (prepared) statements to prevent SQL injection.
"""

import time
import mysql.connector
from mysql.connector import pooling, Error
from app.config import Config

_pool = None


def init_pool(retries: int = 10, delay: int = 3):
    """
    Initialise the MySQL connection pool.
    Retries on failure so the Flask container can start even if MySQL
    is still booting (used together with the docker healthcheck).
    """
    global _pool
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            _pool = pooling.MySQLConnectionPool(
                pool_name=Config.MYSQL_POOL_NAME,
                pool_size=Config.MYSQL_POOL_SIZE,
                host=Config.MYSQL_HOST,
                port=Config.MYSQL_PORT,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DATABASE,
                autocommit=False,
            )
            print(f"[database] Connected to MySQL on attempt {attempt}")
            return
        except Error as err:
            last_err = err
            print(f"[database] MySQL not ready (attempt {attempt}/{retries}): {err}")
            time.sleep(delay)
    raise RuntimeError(f"Could not connect to MySQL after {retries} attempts: {last_err}")


def get_connection():
    """Return a pooled connection. Caller is responsible for closing it."""
    if _pool is None:
        init_pool()
    return _pool.get_connection()


def fetch_one(query: str, params: tuple = ()):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(query, params)
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()


def fetch_all(query: str, params: tuple = ()):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(query, params)
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()


def execute(query: str, params: tuple = ()):
    """
    Execute a single write statement (INSERT/UPDATE/DELETE) in its own
    transaction. Returns the lastrowid (useful for INSERTs).
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        conn.commit()
        last_id = cur.lastrowid
        cur.close()
        return last_id
    except Error:
        conn.rollback()
        raise
    finally:
        conn.close()
