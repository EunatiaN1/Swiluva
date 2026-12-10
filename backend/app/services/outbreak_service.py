"""
Neighbour Outbreak Alert Engine.
When >= 3 distinct users/farms within configurable radius (default 5 km) and same crop
report the same disease label within 7 days, generates an OutbreakAlert and pushes
an 'insight' FeedItem to nearby farms growing that crop.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.database import utcnow
from app.models import Farm, FeedItem, OutbreakAlert, Plot, Scan


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def check_and_trigger_outbreak(
    db: Session,
    origin_farm: Farm,
    crop_type: str,
    disease_label: str,
) -> OutbreakAlert | None:
    if disease_label.endswith("_healthy"):
        return None

    cutoff = utcnow() - timedelta(days=settings.outbreak_window_days)
    recent_scans = (
        db.query(Scan, Farm)
        .join(Farm, Scan.farm_id == Farm.id)
        .filter(
            Scan.crop_type == crop_type,
            Scan.model_label == disease_label,
            Scan.created_at >= cutoff,
        )
        .all()
    )

    nearby_reporters: set[tuple[int | None, int]] = set()
    for scan, farm in recent_scans:
        dist = haversine_km(origin_farm.centroid_lat, origin_farm.centroid_lon, farm.centroid_lat, farm.centroid_lon)
        if dist <= settings.outbreak_radius_km:
            nearby_reporters.add((scan.user_id, scan.farm_id))

    if len(nearby_reporters) < settings.outbreak_min_reports:
        return None

    # Avoid duplicate outbreak alert within same 7-day window for same village/crop/disease
    existing = (
        db.query(OutbreakAlert)
        .filter(
            OutbreakAlert.village_name == origin_farm.village_name,
            OutbreakAlert.crop_type == crop_type,
            OutbreakAlert.disease_label == disease_label,
            OutbreakAlert.issued_at >= cutoff,
        )
        .first()
    )
    if existing:
        existing.report_count = len(nearby_reporters)
        db.commit()
        return existing

    alert = OutbreakAlert(
        village_name=origin_farm.village_name,
        district=origin_farm.village_name,
        crop_type=crop_type,
        disease_label=disease_label,
        report_count=len(nearby_reporters),
        radius_km=settings.outbreak_radius_km,
        center_lat=origin_farm.centroid_lat,
        center_lon=origin_farm.centroid_lon,
    )
    db.add(alert)
    db.flush()

    # Notify all farms within radius growing the same crop via unified FeedItem (insight)
    all_farms = db.query(Farm).all()
    for f in all_farms:
        if haversine_km(origin_farm.centroid_lat, origin_farm.centroid_lon, f.centroid_lat, f.centroid_lon) <= settings.outbreak_radius_km:
            has_crop = db.query(Plot).filter(Plot.farm_id == f.id, Plot.crop_type == crop_type).first()
            if has_crop:
                db.add(
                    FeedItem(
                        farm_id=f.id,
                        item_type="insight",
                        priority_rank=92.0,
                        template_id="feed_tpl.neighbour_outbreak",
                        template_params={
                            "count": len(nearby_reporters),
                            "village": origin_farm.village_name,
                            "disease": disease_label.replace("_", " "),
                            "crop": crop_type,
                        },
                        reason=f"{len(nearby_reporters)} nearby reports within {settings.outbreak_radius_km} km in the past {settings.outbreak_window_days} days.",
                        due_date=utcnow().date() + timedelta(days=2),
                        status="pending",
                        source_tool="disease",
                    )
                )
    db.commit()
    db.refresh(alert)
    return alert
