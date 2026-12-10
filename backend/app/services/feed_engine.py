"""
Step 3: Unified Assistant Feed Engine ("Your Farm This Week").
- Single source of truth (FeedItem table). No separate AgriRecommendation or HazardAlert tables.
- Rules-first ranking: urgency x due_date_proximity x crop_stage_relevance x farmer_history.
- NO LLM in ranking.
- Hard cap: <= 7 active items in the feed at any time.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models import Farm, FeedItem, Plot, SoilRecord
from app.services.hazard_service import evaluate_farm_hazards
from app.services.localisation import build_whatsapp_card, translate
from app.services.weather_engine import get_latest_weather

MAX_FEED_ITEMS = 7


def compute_priority_rank(
    urgency_weight: float,
    due_date: date | None,
    crop_stage_relevance: float = 1.0,
    farmer_history_factor: float = 1.0,
) -> float:
    """Deterministic ranking: urgency x due_date_proximity x crop_stage_relevance x farmer_history."""
    if due_date is None:
        due_proximity = 1.0
    else:
        days_away = max(0, (due_date - date.today()).days)
        if days_away <= 1:
            due_proximity = 1.5
        elif days_away <= 3:
            due_proximity = 1.25
        elif days_away <= 7:
            due_proximity = 1.0
        else:
            due_proximity = 0.75
    return round(urgency_weight * due_proximity * crop_stage_relevance * farmer_history_factor, 2)


def regenerate_feed_for_farm(db: Session, farm: Farm) -> list[FeedItem]:
    """
    Generate/refresh ranked weekly feed items for a farm using Weather, Hazard, Soil, and Plot state.
    Guarantees at least 3 ranked items (mix of action, alert, advice, insight) and strictly <= 7 items.
    """
    snap = get_latest_weather(db, farm)
    hazards = evaluate_farm_hazards(db, farm, horizon_h=48, persist=True)
    plots = db.query(Plot).filter(Plot.farm_id == farm.id, Plot.harvested.is_(False)).all()
    primary_plot = plots[0] if plots else None
    primary_crop = primary_plot.crop_type if primary_plot else "maize"
    area_ha = primary_plot.area_ha if primary_plot else farm.total_area_ha

    # Clear old auto-generated pending items (keep outbreak insights & recent scan actions)
    db.query(FeedItem).filter(
        FeedItem.farm_id == farm.id,
        FeedItem.status == "pending",
        FeedItem.template_id != "feed_tpl.neighbour_outbreak",
    ).delete()
    db.flush()

    today = date.today()
    rain_48h = round((snap.forecast_24h + snap.forecast_72h) / 2.0, 1)

    # Farmer completion history factor (slightly boosts types the farmer acts on)
    done_count = db.query(FeedItem).filter(FeedItem.farm_id == farm.id, FeedItem.status == "done").count()
    history_factor = 1.05 if done_count > 0 else 1.0

    candidates: list[FeedItem] = []

    # 1. Hazard Alert (flood or drought)
    flood_risk = hazards["flood"]["risk_level"]
    drought_risk = hazards["drought"]["risk_level"]
    if flood_risk in ("high", "extreme"):
        due = today + timedelta(days=1)
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="alert",
                priority_rank=compute_priority_rank(70.0, due, 1.2, history_factor),
                template_id="feed_tpl.heavy_rain_alert",
                template_params={"rain_mm": rain_48h},
                reason=f"Flood risk {flood_risk} ({snap.source}): {rain_48h} mm forecast in 48h.",
                due_date=due,
                status="pending",
                source_tool="hazard",
            )
        )
    elif drought_risk in ("moderate", "high", "extreme"):
        due = today + timedelta(days=2)
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="alert",
                priority_rank=compute_priority_rank(65.0, due, 1.15, history_factor),
                template_id="feed_tpl.drought_watch_alert",
                template_params={"soil_moisture": snap.soil_moisture_pct, "spi": snap.spi, "crop": primary_crop},
                reason=f"Drought exposure {drought_risk} ({hazards['rainfall_regime']}): soil moisture {snap.soil_moisture_pct}%, SPI {snap.spi}.",
                due_date=due,
                status="pending",
                source_tool="hazard",
            )
        )
    else:
        # Even in normal conditions, surface a weather-driven alert/watch if rain expected
        due = today + timedelta(days=2)
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="alert",
                priority_rank=compute_priority_rank(45.0, due, 1.0, history_factor),
                template_id="feed_tpl.heavy_rain_alert" if rain_48h >= 25.0 else "feed_tpl.drought_watch_alert",
                template_params=(
                    {"rain_mm": rain_48h}
                    if rain_48h >= 25.0
                    else {"soil_moisture": snap.soil_moisture_pct, "spi": snap.spi, "crop": primary_crop}
                ),
                reason=f"Weather outlook ({snap.source}): {rain_48h} mm expected in 48h.",
                due_date=due,
                status="pending",
                source_tool="weather",
            )
        )

    # 2. Action item (crop protection / scouting ahead of weather)
    action_due = today + timedelta(days=2)
    if primary_crop in ("tomato", "potato") and rain_48h >= 12.0:
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="action",
                priority_rank=compute_priority_rank(60.0, action_due, 1.25, history_factor),
                template_id="feed_tpl.fungicide_before_rain",
                template_params={"crop": primary_crop, "rain_mm": rain_48h},
                reason=f"Humid rain forecast ({rain_48h} mm in 48h) elevates foliar blight risk on {primary_crop}.",
                due_date=action_due,
                status="pending",
                source_tool="weather",
            )
        )
    else:
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="action",
                priority_rank=compute_priority_rank(52.0, action_due, 1.1, history_factor),
                template_id="feed_tpl.scout_weekly",
                template_params={"crop": primary_crop, "area_ha": area_ha, "rain_7d": snap.rainfall_7d},
                reason=f"Weekly crop stage check after {snap.rainfall_7d} mm 7-day rainfall.",
                due_date=action_due,
                status="pending",
                source_tool="weather",
            )
        )

    # 3. Advice item (soil pH / nutrient status)
    latest_soil = None
    if primary_plot:
        latest_soil = (
            db.query(SoilRecord)
            .filter(SoilRecord.plot_id == primary_plot.id)
            .order_by(SoilRecord.created_at.desc())
            .first()
        )
    advice_due = today + timedelta(days=10)
    if latest_soil and latest_soil.ph < 5.6:
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="advice",
                priority_rank=compute_priority_rank(55.0, advice_due, 1.15, history_factor),
                template_id="feed_tpl.soil_acidic_lime",
                template_params={"ph": latest_soil.ph, "crop": primary_crop},
                reason=f"Recorded soil pH {latest_soil.ph} is below optimal range for {primary_crop}.",
                due_date=advice_due,
                status="pending",
                source_tool="soil",
            )
        )
    else:
        ph_val = latest_soil.ph if latest_soil else 6.0
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="advice",
                priority_rank=compute_priority_rank(40.0, advice_due, 1.0, history_factor),
                template_id="feed_tpl.soil_balanced_advice",
                template_params={"ph": ph_val, "crop": primary_crop},
                reason=f"Soil pH {ph_val} supports {primary_crop}; maintain mulch and split feeding.",
                due_date=advice_due,
                status="pending",
                source_tool="soil",
            )
        )

    # 4. Insight item (weekly scouting / secondary plot insight)
    if len(plots) > 1:
        sec_plot = plots[1]
        insight_due = today + timedelta(days=4)
        candidates.append(
            FeedItem(
                farm_id=farm.id,
                item_type="insight",
                priority_rank=compute_priority_rank(38.0, insight_due, 1.0, history_factor),
                template_id="feed_tpl.scout_weekly",
                template_params={"crop": sec_plot.crop_type, "area_ha": sec_plot.area_ha, "rain_7d": snap.rainfall_7d},
                reason=f"Secondary plot ({sec_plot.crop_type}) monitoring based on 7-day CHIRPS rainfall.",
                due_date=insight_due,
                status="pending",
                source_tool="weather",
            )
        )

    for item in candidates:
        db.add(item)
    db.commit()

    return get_ranked_feed(db, farm)


def get_ranked_feed(db: Session, farm: Farm) -> list[FeedItem]:
    """Return strictly <= 7 pending feed items ordered by deterministic priority_rank."""
    items = (
        db.query(FeedItem)
        .filter(FeedItem.farm_id == farm.id, FeedItem.status == "pending")
        .order_by(FeedItem.priority_rank.desc(), FeedItem.due_date.asc())
        .limit(MAX_FEED_ITEMS)
        .all()
    )
    return items


def serialize_feed_items(db: Session, farm: Farm, items: list[FeedItem], language_code: str = "en") -> list[dict[str, Any]]:
    snap = get_latest_weather(db, farm)
    rain_48h = round((snap.forecast_24h + snap.forecast_72h) / 2.0, 1)
    weather_note = f"{rain_48h}mm/48h, SM {snap.soil_moisture_pct}%"

    out = []
    for item in items[:MAX_FEED_ITEMS]:
        text = translate(db, item.template_id, language_code, item.template_params or {})
        wa_card = build_whatsapp_card(
            db,
            language_code=language_code,
            headline=text[:78],
            step1=item.reason[:68],
            step2=translate(db, "feed.done", language_code) + " -> Swiluva",
            weather_note=weather_note,
        )
        disclaimer = None
        if item.source_tool == "hazard":
            disclaimer = translate(db, "disclaimer.not_official_warning", language_code)
        elif item.source_tool == "disease":
            disclaimer = translate(db, "disclaimer.disease_screening", language_code)

        out.append({
            "id": item.id,
            "farm_id": item.farm_id,
            "item_type": item.item_type,
            "item_type_label": translate(db, f"feed.type.{item.item_type}", language_code),
            "priority_rank": item.priority_rank,
            "text": text,
            "reason": item.reason,
            "due_date": item.due_date.isoformat() if item.due_date else None,
            "status": item.status,
            "source_tool": item.source_tool,
            "via_tool_label": translate(db, f"tool.via_{item.source_tool}", language_code),
            "whatsapp_card": wa_card,
            "disclaimer": disclaimer,
            "audio_url": f"/static/audio/ts/{item.template_id.replace('.', '_')}.mp3" if language_code == "ts" else None,
            "created_at": item.created_at.isoformat() + "Z",
        })
    return out
