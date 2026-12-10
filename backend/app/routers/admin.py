"""
Shared Admin Dashboard API — single unified view (no module tabs).
Filterable by country_iso and region_code (e.g., ZA-WC Western Cape).
Supports:
  - Viewing/flagging scans & recording expert labels
  - Viewing feed items
  - Editing hazard thresholds
  - Viewing anonymized conversation logs
  - Viewing alert & outbreak history
  - CSV export per country and per pilot farm
"""
from __future__ import annotations

import csv
import io
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    ConversationMessage,
    Country,
    Farm,
    FeedItem,
    GeminiCallMetric,
    HazardZone,
    OutbreakAlert,
    Region,
    Scan,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


class ExpertReviewBody(BaseModel):
    flagged_for_review: bool | None = None
    expert_label: str | None = None


class ThresholdUpdateBody(BaseModel):
    country_iso: str
    region_code: str | None = None
    flood_rain_24h_mm: float | None = None
    flood_rain_72h_mm: float | None = None
    drought_spi_threshold: float | None = None
    drought_soil_moisture_pct: float | None = None


def _filter_farm_ids(db: Session, country_iso: str | None, region_code: str | None) -> list[int]:
    q = db.query(Farm)
    if country_iso:
        c = db.query(Country).filter(Country.iso_code == country_iso.upper()).first()
        if c:
            q = q.filter(Farm.country_id == c.id)
        else:
            return []
    if region_code:
        r = db.query(Region).filter(Region.region_code == region_code).first()
        if r:
            q = q.filter(Farm.region_id == r.id)
        else:
            return []
    return [f.id for f in q.all()]


@router.get("/dashboard")
def get_admin_dashboard(
    country_iso: str | None = None,
    region_code: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    countries = db.query(Country).order_by(Country.iso_code).all()
    regions = db.query(Region).order_by(Region.region_code).all()
    farm_ids = _filter_farm_ids(db, country_iso, region_code)

    farms = db.query(Farm).filter(Farm.id.in_(farm_ids)).all() if farm_ids else []
    scans = (
        db.query(Scan).filter(Scan.farm_id.in_(farm_ids)).order_by(Scan.created_at.desc()).limit(50).all()
        if farm_ids
        else []
    )
    feed_items = (
        db.query(FeedItem).filter(FeedItem.farm_id.in_(farm_ids)).order_by(FeedItem.priority_rank.desc()).limit(60).all()
        if farm_ids
        else []
    )
    hazards = (
        db.query(HazardZone).filter(HazardZone.farm_id.in_(farm_ids), HazardZone.forecast_horizon_h == 48).all()
        if farm_ids
        else []
    )
    convs = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.farm_id.in_(farm_ids))
        .order_by(ConversationMessage.created_at.desc())
        .limit(40)
        .all()
        if farm_ids
        else []
    )
    outbreaks = db.query(OutbreakAlert).order_by(OutbreakAlert.issued_at.desc()).limit(25).all()
    gemini_total = db.query(GeminiCallMetric).count()
    gemini_ok = db.query(GeminiCallMetric).filter(GeminiCallMetric.success.is_(True)).count()

    return {
        "filters": {
            "countries": [{"iso_code": c.iso_code, "name": c.name, "hazard_thresholds": (c.config_json or {}).get("hazard_thresholds", {})} for c in countries],
            "regions": [{"region_code": r.region_code, "name": r.name, "country_id": r.country_id, "hazard_thresholds": (r.config_json or {}).get("hazard_thresholds", {})} for r in regions],
            "active_country_iso": country_iso,
            "active_region_code": region_code,
        },
        "farms": [
            {
                "id": f.id,
                "slug": f.slug,
                "name": f.name,
                "village_name": f.village_name,
                "centroid_lat": f.centroid_lat,
                "centroid_lon": f.centroid_lon,
                "hazard_profile": f.hazard_profile,
                "total_area_ha": f.total_area_ha,
            }
            for f in farms
        ],
        "scans": [
            {
                "id": s.id,
                "farm_id": s.farm_id,
                "crop_type": s.crop_type,
                "model_label": s.model_label,
                "confidence": s.confidence,
                "urgency": s.urgency,
                "flagged_for_review": s.flagged_for_review,
                "expert_label": s.expert_label,
                "created_at": s.created_at.isoformat() + "Z",
            }
            for s in scans
        ],
        "feed_items": [
            {
                "id": it.id,
                "farm_id": it.farm_id,
                "item_type": it.item_type,
                "priority_rank": it.priority_rank,
                "source_tool": it.source_tool,
                "status": it.status,
                "reason": it.reason,
                "due_date": it.due_date.isoformat() if it.due_date else None,
            }
            for it in feed_items
        ],
        "hazard_zones": [
            {
                "id": h.id,
                "farm_id": h.farm_id,
                "hazard_type": h.hazard_type,
                "risk_level": h.risk_level,
                "why_explanation": h.why_explanation,
                "last_updated": h.last_updated.isoformat() + "Z",
            }
            for h in hazards
        ],
        "anonymized_conversations": [
            {
                "id": c.id,
                "farm_id": c.farm_id,
                "anon_user_hash": f"farmer-{c.user_id % 997:03d}",
                "role": c.role,
                "text": c.text_local,
                "source_tool": c.source_tool,
                "gemini_used": c.gemini_used,
                "created_at": c.created_at.isoformat() + "Z",
            }
            for c in convs
        ],
        "outbreak_alerts": [
            {
                "id": o.id,
                "village_name": o.village_name,
                "crop_type": o.crop_type,
                "disease_label": o.disease_label,
                "report_count": o.report_count,
                "radius_km": o.radius_km,
                "issued_at": o.issued_at.isoformat() + "Z",
            }
            for o in outbreaks
        ],
        "gemini_metrics": {"total_calls": gemini_total, "successful_calls": gemini_ok},
    }


@router.patch("/scans/{scan_id}/review")
def review_scan(scan_id: int, body: ExpertReviewBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    scan = db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    if body.flagged_for_review is not None:
        scan.flagged_for_review = body.flagged_for_review
    if body.expert_label is not None:
        scan.expert_label = body.expert_label
    db.commit()
    return {
        "scan_id": scan.id,
        "flagged_for_review": scan.flagged_for_review,
        "expert_label": scan.expert_label,
    }


@router.patch("/thresholds")
def update_hazard_thresholds(body: ThresholdUpdateBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    if body.region_code:
        region = db.query(Region).filter(Region.region_code == body.region_code).first()
        if not region:
            raise HTTPException(status_code=404, detail="Region not found")
        cfg = dict(region.config_json or {})
        th = dict(cfg.get("hazard_thresholds") or {})
        for field in ("flood_rain_24h_mm", "flood_rain_72h_mm", "drought_spi_threshold", "drought_soil_moisture_pct"):
            val = getattr(body, field)
            if val is not None:
                th[field] = val
        cfg["hazard_thresholds"] = th
        region.config_json = cfg
        db.commit()
        return {"scope": region.region_code, "hazard_thresholds": th}

    country = db.query(Country).filter(Country.iso_code == body.country_iso.upper()).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    cfg = dict(country.config_json or {})
    th = dict(cfg.get("hazard_thresholds") or {})
    for field in ("flood_rain_24h_mm", "flood_rain_72h_mm", "drought_spi_threshold", "drought_soil_moisture_pct"):
        val = getattr(body, field)
        if val is not None:
            th[field] = val
    cfg["hazard_thresholds"] = th
    country.config_json = cfg
    db.commit()
    return {"scope": country.iso_code, "hazard_thresholds": th}


@router.get("/export.csv")
def export_csv(
    country_iso: str | None = None,
    region_code: str | None = None,
    farm_id: int | None = None,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    if farm_id is not None:
        farm_ids = [farm_id]
    else:
        farm_ids = _filter_farm_ids(db, country_iso, region_code)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["farm_id", "farm_name", "item_id", "item_type", "priority_rank", "source_tool", "status", "due_date", "reason"])

    if farm_ids:
        rows = (
            db.query(FeedItem, Farm)
            .join(Farm, FeedItem.farm_id == Farm.id)
            .filter(FeedItem.farm_id.in_(farm_ids))
            .order_by(Farm.id, FeedItem.priority_rank.desc())
            .all()
        )
        for item, farm in rows:
            writer.writerow([
                farm.id,
                farm.name,
                item.id,
                item.item_type,
                item.priority_rank,
                item.source_tool,
                item.status,
                item.due_date.isoformat() if item.due_date else "",
                item.reason,
            ])

    buf.seek(0)
    filename = f"swiluva_export_{farm_id or region_code or country_iso or 'all'}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
