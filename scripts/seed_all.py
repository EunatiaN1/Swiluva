#!/usr/bin/env python3
"""CLI entrypoint to seed languages, translations, countries, regions, and 13 pilot farms."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal, init_db  # noqa: E402
from app.services.seed_service import seed_all  # noqa: E402


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        stats = seed_all(db)
        print("Swiluva seed completed:", stats)
    finally:
        db.close()


if __name__ == "__main__":
    main()
