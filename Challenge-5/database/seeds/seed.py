"""Standalone seed runner for InjectCRM Phase 0 + Stage 1."""
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal
from app.services.seed_service import seed_database


def main() -> None:
    db = SessionLocal()
    try:
        seed_database(db)
        print("InjectCRM database seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
