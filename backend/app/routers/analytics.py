from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnalyticsEvent

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


class EventBody(BaseModel):
    user_id: int | None = None
    farm_id: int | None = None
    event_type: str  # whatsapp_forward | voice_playback | session_start | feed_view | scan_repeat
    payload: dict[str, Any] = {}


@router.post("/events")
def log_event(body: EventBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    ev = AnalyticsEvent(
        user_id=body.user_id,
        farm_id=body.farm_id,
        event_type=body.event_type,
        payload=body.payload,
    )
    db.add(ev)
    db.commit()
    return {"id": ev.id, "recorded": True}
