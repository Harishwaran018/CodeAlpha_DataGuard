"""Use a dedicated demo database, seeded once on first launch."""
from . import main

main.DB_PATH = main.BASE_DIR / "data" / "demo_records.db"
main.initialize_database(demo=True)
app = main.app
