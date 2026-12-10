"""
Step 1: Shared Localisation Layer.
- All 7 languages (en, sw, fr, pt, ts, zu, st) active globally from day one.
- No per-country language gating.
- Adding a new language requires only Translation / Language DB entries (zero code changes).
- English fallback guaranteed for every string_id.
"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Language, RecommendationTemplate, Translation


def seed_localisation(db: Session) -> dict[str, int]:
    seed_path = settings.configs_dir / "seeds" / "translations_seed.json"
    data = json.loads(seed_path.read_text(encoding="utf-8"))

    lang_count = 0
    for item in data["languages"]:
        existing = db.get(Language, item["code"])
        if not existing:
            db.add(Language(**item))
            lang_count += 1

    db.flush()

    tr_count = 0
    existing_tr = {
        (t.string_id, t.language_code)
        for t in db.query(Translation.string_id, Translation.language_code).all()
    }
    for item in data["translations"]:
        key = (item["string_id"], item["language_code"])
        if key not in existing_tr:
            db.add(Translation(**item))
            tr_count += 1

    rec_count = 0
    existing_rec = {
        (r.template_id, r.language_code)
        for r in db.query(RecommendationTemplate.template_id, RecommendationTemplate.language_code).all()
    }
    for item in data["recommendation_templates"]:
        key = (item["template_id"], item["language_code"])
        if key not in existing_rec:
            db.add(RecommendationTemplate(**item))
            rec_count += 1

    db.commit()
    return {"languages_added": lang_count, "translations_added": tr_count, "rec_templates_added": rec_count}


def list_active_languages(db: Session) -> list[dict[str, Any]]:
    rows = db.query(Language).filter(Language.active.is_(True)).order_by(Language.code).all()
    return [
        {
            "code": r.code,
            "name": r.name,
            "native_name": r.native_name,
            "tts_available": r.tts_available,
            "active": r.active,
        }
        for r in rows
    ]


def translate(
    db: Session,
    string_id: str,
    language_code: str = "en",
    params: dict[str, Any] | None = None,
) -> str:
    """Resolve string_id in requested language, falling back to English if missing."""
    row = (
        db.query(Translation)
        .filter(Translation.string_id == string_id, Translation.language_code == language_code)
        .first()
    )
    if not row and language_code != "en":
        row = (
            db.query(Translation)
            .filter(Translation.string_id == string_id, Translation.language_code == "en")
            .first()
        )
    text = row.text if row else string_id
    if params:
        try:
            text = text.format(**params)
        except Exception:
            pass
    return text


def get_translation_bundle(db: Session, language_code: str = "en") -> dict[str, str]:
    """Return full key->text dictionary with English fallback for offline caching."""
    en_rows = db.query(Translation).filter(Translation.language_code == "en").all()
    bundle = {r.string_id: r.text for r in en_rows}
    if language_code != "en":
        lang_rows = db.query(Translation).filter(Translation.language_code == language_code).all()
        for r in lang_rows:
            bundle[r.string_id] = r.text
    return bundle


def get_recommendation_template(
    db: Session,
    crop_type: str,
    recommendation_type: str,
    language_code: str = "en",
) -> dict[str, Any]:
    row = (
        db.query(RecommendationTemplate)
        .filter(
            RecommendationTemplate.crop_type == crop_type,
            RecommendationTemplate.recommendation_type == recommendation_type,
            RecommendationTemplate.language_code == language_code,
        )
        .first()
    )
    if not row and language_code != "en":
        row = (
            db.query(RecommendationTemplate)
            .filter(
                RecommendationTemplate.crop_type == crop_type,
                RecommendationTemplate.recommendation_type == recommendation_type,
                RecommendationTemplate.language_code == "en",
            )
            .first()
        )
    if not row:
        return {
            "template_id": f"{crop_type}.{recommendation_type}",
            "text": translate(db, "disclaimer.disease_screening", language_code),
            "audio_url": None,
        }
    return {
        "template_id": row.template_id,
        "text": row.text,
        "audio_url": row.audio_url,
    }


def build_whatsapp_card(
    db: Session,
    language_code: str,
    headline: str,
    step1: str,
    step2: str,
    weather_note: str,
) -> str:
    """Build a forwardable WhatsApp message card strictly under 300 characters."""
    card = translate(
        db,
        "whatsapp.card_template",
        language_code,
        {
            "headline": headline[:80],
            "step1": step1[:70],
            "step2": step2[:70],
            "weather_note": weather_note[:55],
        },
    )
    if len(card) > 295:
        card = card[:292] + "..."
    return card
