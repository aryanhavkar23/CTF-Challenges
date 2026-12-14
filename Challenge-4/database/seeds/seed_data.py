import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.seed import reset_and_seed_database  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402


def main() -> None:
    recreate = "--recreate" in sys.argv
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=recreate)
    print("BLACK LEDGER database seeded successfully.")


if __name__ == "__main__":
    main()
