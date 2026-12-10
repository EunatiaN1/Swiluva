"""
WhatsApp Business Cloud API Integration:
  - Outbound forwardable cards (<= 300 chars in farmer's selected language)
  - Inbound leaf photo -> Disease Screening tool -> same result as app
  - Inbound text question -> Ask Swiluva Conversation Orchestrator -> same result as app
  - Group assistant mode: weekly feed summaries & outbreak alerts
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import Farm, Plot, User
from app.services.conversation_orchestrator import handle_conversation_turn
from app.services.disease_service import screen_leaf_photo
from app.services.feed_engine import get_ranked_feed, serialize_feed_items
from app.services.localisation import build_whatsapp_card


def handle_inbound_whatsapp(
    db: Session,
    from_phone: str,
    text_body: str | None = None,
    image_bytes: bytes | None = None,
    language_override: str | None = None,
) -> dict[str, Any]:
    user = db.query(User).filter(User.phone == from_phone).first()
    if not user:
        user = db.query(User).first()
    farm = db.query(Farm).filter(Farm.owner_user_id == user.id).first() if user else db.query(Farm).first()
    if not farm:
        return {"reply_text": "Swiluva: No farm profile linked to this phone number yet."}

    lang = language_override or (user.preferred_language if user else "en")

    if image_bytes:
        plot = (
            db.query(Plot)
            .filter(Plot.farm_id == farm.id, Plot.crop_type.in_(["tomato", "potato"]))
            .first()
        )
        if not plot:
            return {"reply_text": "Swiluva: Leaf screening currently supports tomato and potato plots."}
        res = screen_leaf_photo(db, farm, plot, image_bytes, filename="whatsapp_leaf.jpg", user_id=user.id if user else None, language_code=lang)
        top = res["top_2_labels"][0]
        card = build_whatsapp_card(
            db,
            language_code=lang,
            headline=f"{top['display_name']} ({int(top['confidence']*100)}%)",
            step1=res["recommended_next_steps"][:68],
            step2=res["disclaimer"][:68],
            weather_note=res["weather_context"][:52],
        )
        return {"mode": "disease_screening", "reply_text": card, "result": res}

    if text_body:
        turn = handle_conversation_turn(db, user, farm, text_body, language_code=lang, use_gemini=True)
        return {"mode": "conversation", "reply_text": turn["whatsapp_card"], "full_text": turn["text"], "turn": turn}

    # Default: weekly group summary
    items = serialize_feed_items(db, farm, get_ranked_feed(db, farm), language_code=lang)
    summary_card = items[0]["whatsapp_card"] if items else "Swiluva: Your farm plan is up to date."
    return {"mode": "weekly_summary", "reply_text": summary_card, "items_count": len(items)}
