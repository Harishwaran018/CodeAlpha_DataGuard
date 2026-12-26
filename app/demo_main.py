"""
Isolated FastAPI entrypoint for running DataGuard against the demo SQLite database.

Usage (from CodeAlpha-Data-Redundancy directory):
    python -m uvicorn app.demo_main:app --reload
"""

from . import main

main.DB_PATH = main.BASE_DIR / "data" / "demo_records.db"
main.initialize_database()

app = main.app
