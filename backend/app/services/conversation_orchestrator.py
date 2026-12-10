"""
Step 5: Conversation Surface Orchestrator ("Ask Swiluva").
- Rules-first intent routing (NO LLM in routing).
- Templated responses first (complete & useful offline/without Gemini).
- Optional Gemini phrasing second (if online, paid/free tier valid, and farmer consented).
- Every tool-backed response carries a 'via [tool name]' tag and forwardable WhatsApp card.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import ConversationMessage, Farm, Plot, SoilRecord, User
from app.services.feed_engine import get_ranked_feed, serialize_feed_items
from app.services.gemini_proxy import phrase_with_gemini
from app.services.hazard_service import evaluate_farm_hazards
from app.services.localisation import build_whatsapp_card, translate
from app.services.soil_service import analyze_soil
from app.services.weather_engine import get_latest_weather


def _detect_intent(message: str) -> str:
    q = message.lower()
    if any(k in q for k in ("why", "reason", "explain", "kwa nini", "pourquoi", "porquê", "hikwalaho", "kungani", "hobaneng")):
        return "why_feed_item"
    if any(k in q for k in ("flood", "drought", "risk", "rain", "storm", "mafuriko", "ukame", "inondation", "cheia", "ndhambi", "izikhukhula", "merwallo")):
        return "hazard_risk"
    if any(k in q for k in ("soil", "ph", "npk", "lime", "fertiliser", "fertilizer", "udongo", "sol", "solo", "misava", "inhlabathi", "mobu")):
        return "soil_check"
    if any(k in q for k in ("spot", "leaf", "leaves", "blight", "curl", "wilt", "yellow", "disease", "jani", "feuille", "folha", "tluka", "iqabunga", "lehlaku")):
        return "disease_prompt"
    return "weekly_plan"


def handle_conversation_turn(
    db: Session,
    user: User,
    farm: Farm,
    user_text: str,
    language_code: str | None = None,
    use_gemini: bool = True,
) -> dict[str, Any]:
    lang = language_code or user.preferred_language or "en"

    # Log user message
    db.add(
        ConversationMessage(
            user_id=user.id,
            farm_id=farm.id,
            role="user",
            text_local=user_text,
            gemini_used=False,
        )
    )
    db.flush()

    intent = _detect_intent(user_text)
    snap = get_latest_weather(db, farm)
    rain_48h = round((snap.forecast_24h + snap.forecast_72h) / 2.0, 1)

    source_tool: str = "weather"
    tool_payload: dict[str, Any] | None = None
    disclaimer: str | None = None

    if intent == "hazard_risk":
        source_tool = "hazard"
        hz = evaluate_farm_hazards(db, farm, horizon_h=48, language_code=lang, persist=True)
        tool_payload = hz
        actions_str = "; ".join(hz["flood"]["protective_actions"][:2]) if hz["flood"]["risk_level"] in ("high", "extreme") else hz["drought"]["protective_actions"][0]
        templated = translate(
            db,
            "conv.hazard_summary",
            lang,
            {
                "farm_name": farm.name,
                "flood_level": hz["flood"]["risk_level"],
                "drought_level": hz["drought"]["risk_level"],
                "rain_48h": rain_48h,
                "actions": actions_str,
            },
        )
        disclaimer = translate(db, "disclaimer.not_official_warning", lang)

    elif intent == "soil_check":
        source_tool = "soil"
        plot = db.query(Plot).filter(Plot.farm_id == farm.id).first()
        latest_soil = (
            db.query(SoilRecord).filter(SoilRecord.plot_id == plot.id).order_by(SoilRecord.created_at.desc()).first()
            if plot
            else None
        )
        ph = latest_soil.ph if latest_soil else 5.8
        n = latest_soil.nitrogen if latest_soil else 40.0
        p = latest_soil.phosphorus if latest_soil else 20.0
        k = latest_soil.potassium if latest_soil else 130.0
        om = latest_soil.organic_matter if latest_soil else 2.0
        soil_res = analyze_soil(db, farm, plot, ph, n, p, k, om, source="manual", language_code=lang, save_record=False)
        tool_payload = soil_res
        crop_names = ", ".join(c["crop_type"] for c in soil_res["suitable_crops"][:4])
        templated = translate(db, "conv.soil_summary", lang, {"ph": ph, "crops": crop_names})
        disclaimer = translate(db, "disclaimer.soil_no_photo", lang)

    elif intent == "disease_prompt":
        source_tool = "disease"
        templated = translate(db, "conv.ask_leaf_photo", lang)
        disclaimer = translate(db, "disclaimer.disease_screening", lang)

    elif intent == "why_feed_item":
        source_tool = "weather"
        feed_items = get_ranked_feed(db, farm)
        top_reason = feed_items[0].reason if feed_items else "Based on your current crop stage and weather snapshot."
        templated = translate(
            db,
            "conv.why_feed_item",
            lang,
            {
                "reason": top_reason,
                "source": snap.source,
                "captured_at": snap.captured_at.strftime("%Y-%m-%d %H:%M UTC"),
            },
        )

    else:  # weekly_plan ("What should I do this week?")
        source_tool = "weather"
        feed_items = serialize_feed_items(db, farm, get_ranked_feed(db, farm), language_code=lang)
        top_summary = " | ".join(f"[{it['item_type_label']}] {it['text']}" for it in feed_items[:3])
        templated = translate(
            db,
            "conv.weekly_summary",
            lang,
            {
                "farm_name": farm.name,
                "top_items": top_summary or "Scout your plots this week.",
                "rain_48h": rain_48h,
                "soil_moisture": snap.soil_moisture_pct,
            },
        )

    # Optional Gemini phrasing (strictly after rules-first templated response)
    final_text = templated
    gemini_used = False
    fallback_reason = "disabled_by_caller"
    if use_gemini:
        gem = phrase_with_gemini(db, user.id, templated, user_text, language_code=lang)
        final_text = gem["text"]
        gemini_used = gem["gemini_used"]
        fallback_reason = gem["fallback_reason"]

    audio_url = f"/static/audio/ts/conv_{intent}.mp3" if lang == "ts" else None
    msg = ConversationMessage(
        user_id=user.id,
        farm_id=farm.id,
        role="assistant",
        text_local=final_text,
        audio_url=audio_url,
        source_tool=source_tool,
        gemini_used=gemini_used,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    wa_card = build_whatsapp_card(
        db,
        language_code=lang,
        headline=final_text[:78],
        step1=f"Intent: {intent.replace('_', ' ')}",
        step2=translate(db, f"tool.via_{source_tool}", lang),
        weather_note=f"{rain_48h}mm/48h, SM {snap.soil_moisture_pct}%",
    )

    return {
        "message_id": msg.id,
        "intent": intent,
        "text": final_text,
        "templated_text": templated,
        "source_tool": source_tool,
        "via_tool_label": translate(db, f"tool.via_{source_tool}", lang),
        "gemini_used": gemini_used,
        "gemini_fallback_reason": fallback_reason,
        "disclaimer": disclaimer,
        "audio_url": audio_url,
        "whatsapp_card": wa_card,
        "tool_payload": tool_payload,
    }
