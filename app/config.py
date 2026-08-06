"""
config.py
---------
Centralised application configuration.
All values are sourced from environment variables (.env) so the same
code base works identically in local dev, Docker, and production.
"""

import os
from datetime import timedelta


class Config:
    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.getenv("SESSION_HOURS", 2)))

    # MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "banking_system")

    # Connection pool
    MYSQL_POOL_NAME = "banking_pool"
    MYSQL_POOL_SIZE = int(os.getenv("MYSQL_POOL_SIZE", 5))

    # Business rules
    DEFAULT_OPENING_BALANCE = 10000.00
    MAX_FAILED_LOGIN_ATTEMPTS = 5  # account gets auto-blocked after this many

    # CORS
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
