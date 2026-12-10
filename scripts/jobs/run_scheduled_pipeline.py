#!/usr/bin/env python3
"""
Scheduled Swiluva Pipeline Job (invoked via systemd timer or cron on Oracle Cloud ARM64):
  1. Weather snapshot & NDVI update (pre-processed GEE / Digital Earth Africa outputs)
  2. Hazard zone generation (0h, 24h, 48h)
  3. Unified Feed regeneration (rules-first, <= 7 items)
  4. Outbreak alert verification & multi-channel alert dispatch logging
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal  # noqa: E402
from app.models import Farm, FeedItem  # noqa: E402
from app.services.feed_engine import regenerate_feed_for_farm  # noqa: E402
from app.services.hazard_service import evaluate_farm_hazards  # noqa: E402
from app.services.weather_engine import refresh_weather_for_farm  # noqa: E402


def run_all() -> None:
    db = SessionLocal()
    try:
        farms = db.query(Farm).all()
        alerts_ready = 0
        for farm in farms:
            refresh_weather_for_farm(db, farm)
            for horizon in (0, 24, 48):
                evaluate_farm_hazards(db, farm, horizon_h=horizon, persist=True)
            items = regenerate_feed_for_farm(db, farm)
            alerts_ready += sum(1 for i in items if i.item_type == "alert")
        print(
            f"[{datetime.utcnow().isoformat()}Z] Swiluva pipeline finished: "
            f"{len(farms)} farms updated, {alerts_ready} active alert feed items ready for WhatsApp/SMS/push dispatch."
        )
    finally:
        db.close()


if __name__ == "__main__":
    run_all()
