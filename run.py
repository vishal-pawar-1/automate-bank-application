"""
run.py
------
Entry point used both for local `python run.py` execution and as the
target for Gunicorn inside Docker (app object: `run:app`).
"""

import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=debug)
