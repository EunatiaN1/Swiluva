from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ConsentLog, ConversationMessage, Farm, User
from app.services.conversation_orchestrator import handle_conversation_turn
from app.services.gemini_proxy import has_gemini_consent

router = APIRouter(prefix="/api/conversation", tags=["conversation"])


class AskBody(BaseModel):
    user_id: int
    farm_id: int
    message: str
    language_code: str | None = None
    use_gemini: bool = True


class ConsentBody(BaseModel):
    user_id: int
    granted: bool


@router.post("/ask")
def ask_swiluva(body: AskBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.get(User, body.user_id)
    farm = db.get(Farm, body.farm_id)
    if not user or not farm:
        raise HTTPException(status_code=404, detail="User or farm not found")
    return handle_conversation_turn(
        db,
        user=user,
        farm=farm,
        user_text=body.message,
        language_code=body.language_code,
        use_gemini=body.use_gemini,
    )


@router.get("/history/{farm_id}")
def get_history(farm_id: int, limit: int = 30, db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.farm_id == farm_id)
        .order_by(ConversationMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "text": m.text_local,
                "source_tool": m.source_tool,
                "gemini_used": m.gemini_used,
                "audio_url": m.audio_url,
                "created_at": m.created_at.isoformat() + "Z",
            }
            for m in reversed(rows)
        ]
    }


@router.get("/consent/{user_id}")
def get_consent_status(user_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    latest = (
        db.query(ConsentLog)
        .filter(ConsentLog.user_id == user_id, ConsentLog.consent_type == "gemini_processing")
        .order_by(ConsentLog.timestamp.desc())
        .first()
    )
    return {
        "user_id": user_id,
        "has_decided": latest is not None,
        "granted": has_gemini_consent(db, user_id),
        "timestamp": latest.timestamp.isoformat() + "Z" if latest else None,
    }


@router.post("/consent")
def record_consent(body: ConsentBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.get(User, body.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    log = ConsentLog(user_id=user.id, consent_type="gemini_processing", granted=body.granted)
    db.add(log)
    db.commit()
    db.refresh(log)
    return {
        "consent_id": log.id,
        "user_id": user.id,
        "granted": log.granted,
        "timestamp": log.timestamp.isoformat() + "Z",
    }
