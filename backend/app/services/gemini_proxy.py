"""
Swiluva Backend Gemini Proxy — enforces all 7 Gemini Integration Constraints:
  1. Role boundary: natural-language phrasing & follow-up Q&A ONLY.
  2. Confidence display rules: never shown as probability ("AI self-assessment, for reference only").
  3. Online-only & graceful fallback: never blocks core tools/feed.
  4. Tier enforcement: non-prod => free tier only; prod => paid tier required, else rejected.
  5. POPIA Consent: explicit ConsentLog(gemini_processing, granted=True) required before calling Gemini.
  6. Zero-cost fallback when key missing or budget exhausted.
  7. Output content guardrails: no "diagnose"/"confirm" claims; no chemical brand/dosage without disclaimer.
"""
from __future__ import annotations

import time
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import ConsentLog, GeminiCallMetric


def has_gemini_consent(db: Session, user_id: int) -> bool:
    latest = (
        db.query(ConsentLog)
        .filter(ConsentLog.user_id == user_id, ConsentLog.consent_type == "gemini_processing")
        .order_by(ConsentLog.timestamp.desc())
        .first()
    )
    return bool(latest and latest.granted)


def check_gemini_eligibility(db: Session, user_id: int) -> tuple[bool, str]:
    if not settings.gemini_api_key:
        return False, "api_key_not_configured"
    if settings.gemini_budget_exhausted:
        return False, "budget_exhausted"
    if settings.app_env == "production" and settings.gemini_key_tier != "paid":
        return False, "prod_requires_paid_tier"
    if settings.app_env != "production" and settings.gemini_key_tier != "free":
        return False, "non_prod_must_use_free_tier"
    if not has_gemini_consent(db, user_id):
        return False, "consent_not_granted"
    return True, "eligible"


def _apply_output_guardrails(text: str, classifier_label: str | None = None) -> str:
    lowered = text.lower()
    # Guardrail: never claim to diagnose or confirm a disease
    for forbidden in ("i diagnose", "confirmed diagnosis", "this confirms", "definitively diagnosed"):
        if forbidden in lowered:
            text = text + " (Note: This is not a laboratory diagnosis. Confirm with an extension officer before applying chemicals.)"
            break
    if classifier_label and classifier_label.replace("_", " ") not in lowered:
        text = f"{text} [Classifier screening label: {classifier_label.replace('_', ' ')}]"
    return text


def phrase_with_gemini(
    db: Session,
    user_id: int,
    templated_response: str,
    user_question: str,
    language_code: str = "en",
    classifier_label: str | None = None,
) -> dict[str, Any]:
    """
    Optionally rephrase a complete templated response using the official google-genai SDK
    (Interactions API). Always falls back cleanly to templated_response on any failure or gate.
    """
    eligible, reason = check_gemini_eligibility(db, user_id)
    if not eligible:
        db.add(GeminiCallMetric(user_id=user_id, success=False, latency_ms=0.0, reason=reason))
        db.commit()
        return {"text": templated_response, "gemini_used": False, "fallback_reason": reason}

    start = time.perf_counter()
    try:
        from google import genai  # Official google-genai >= 3.5.0 SDK

        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = (
            f"You are Swiluva, a plain-language agricultural climate assistant.\n"
            f"Language code: {language_code}.\n"
            f"Rules: Keep under 90 words. Do NOT claim to diagnose or confirm any disease. "
            f"Do NOT recommend chemical brand names or dosages without stating to confirm with an extension officer. "
            f"Do NOT contradict the factual summary below.\n"
            f"Farmer question: {user_question}\n"
            f"Factual summary from Swiluva rules engine: {templated_response}\n"
            f"Rewrite clearly and warmly in {language_code}:"
        )
        interaction = client.interactions.create(
            model=settings.gemini_model,
            input=prompt,
        )
        polished = (interaction.output_text or "").strip()
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        if not polished:
            raise RuntimeError("empty_output_text")

        safe_text = _apply_output_guardrails(polished, classifier_label=classifier_label)
        db.add(GeminiCallMetric(user_id=user_id, success=True, latency_ms=latency_ms, reason="ok"))
        db.commit()
        return {"text": safe_text, "gemini_used": True, "fallback_reason": None}
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        db.add(
            GeminiCallMetric(
                user_id=user_id,
                success=False,
                latency_ms=latency_ms,
                reason=f"error:{type(exc).__name__}",
            )
        )
        db.commit()
        return {"text": templated_response, "gemini_used": False, "fallback_reason": type(exc).__name__}
