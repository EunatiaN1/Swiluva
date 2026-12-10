"""
Africa's Talking USSD Minimal Channel (Non-Smartphone Reach).
Supports three queries in all 7 languages (<= 140 character summaries):
  1. What should I do on my farm this week?
  2. Any disease outbreak near me?
  3. Any flood or drought warning for my area?
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Farm, OutbreakAlert, User
from app.services.feed_engine import get_ranked_feed, serialize_feed_items
from app.services.hazard_service import evaluate_farm_hazards
from app.services.localisation import translate
from app.services.outbreak_service import haversine_km
from app.services.weather_engine import get_latest_weather


def _clip_ussd(text: str, limit: int = 140) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def handle_ussd_session(
    db: Session,
    phone_number: str,
    text: str,
    language_override: str | None = None,
) -> str:
    user = db.query(User).filter(User.phone == phone_number).first()
    if not user:
        user = db.query(User).first()
    farm = db.query(Farm).filter(Farm.owner_user_id == user.id).first() if user else db.query(Farm).first()
    lang = language_override or (user.preferred_language if user else "en")

    choice = (text or "").strip().split("*")[-1]

    if choice == "":
        return translate(db, "ussd.menu", lang)

    if not farm:
        return "END Swiluva: Register your farm via extension officer or SMS."

    if choice == "1":
        items = serialize_feed_items(db, farm, get_ranked_feed(db, farm), language_code=lang)
        summary = items[0]["text"] if items else "Scout your plots this week."
        resp = translate(db, "ussd.weekly_action", lang, {"summary": summary})
        return _clip_ussd(resp)

    if choice == "2":
        alerts = db.query(OutbreakAlert).order_by(OutbreakAlert.issued_at.desc()).all()
        nearby = None
        for a in alerts:
            if haversine_km(farm.centroid_lat, farm.centroid_lon, a.center_lat, a.center_lon) <= a.radius_km:
                nearby = a
                break
        if not nearby:
            return _clip_ussd(translate(db, "ussd.no_outbreak", lang))
        resp = translate(
            db,
            "ussd.outbreak_found",
            lang,
            {
                "count": nearby.report_count,
                "village": nearby.village_name,
                "disease": nearby.disease_label.replace("_", " "),
                "crop": nearby.crop_type,
            },
        )
        return _clip_ussd(resp)

    if choice == "3":
        hz = evaluate_farm_hazards(db, farm, horizon_h=48, language_code=lang, persist=False)
        snap = get_latest_weather(db, farm)
        rain_48h = round((snap.forecast_24h + snap.forecast_72h) / 2.0, 1)
        resp = translate(
            db,
            "ussd.hazard_status",
            lang,
            {
                "farm": farm.name[:18],
                "flood": hz["flood"]["risk_level"],
                "drought": hz["drought"]["risk_level"],
                "rain": rain_48h,
            },
        )
        return _clip_ussd(resp)

    return translate(db, "ussd.menu", lang)
