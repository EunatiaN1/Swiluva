from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnalyticsEvent, Farm, FeedItem
from app.services.feed_engine import get_ranked_feed, regenerate_feed_for_farm, serialize_feed_items

router = APIRouter(prefix="/api/feed", tags=["feed"])


class FeedActionBody(BaseModel):
    status: str  # done | dismissed
    user_id: int | None = None


@router.get("/{farm_id}")
def get_unified_feed(farm_id: int, lang: str = "en", db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    items = get_ranked_feed(db, farm)
    if not items:
        items = regenerate_feed_for_farm(db, farm)
    serialized = serialize_feed_items(db, farm, items, language_code=lang)
    return {
        "farm_id": farm.id,
        "farm_name": farm.name,
        "language_code": lang,
        "max_items": 7,
        "items": serialized,
    }


@router.post("/{farm_id}/regenerate")
def regenerate_feed(farm_id: int, lang: str = "en", db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    items = regenerate_feed_for_farm(db, farm)
    return {"farm_id": farm.id, "items": serialize_feed_items(db, farm, items, language_code=lang)}


@router.patch("/items/{item_id}")
def update_feed_item_status(item_id: int, body: FeedActionBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.get(FeedItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Feed item not found")
    if body.status not in ("done", "dismissed"):
        raise HTTPException(status_code=400, detail="status must be 'done' or 'dismissed'")
    item.status = body.status
    if body.status == "done":
        item.completed_at = datetime.utcnow()
    db.add(
        AnalyticsEvent(
            user_id=body.user_id,
            farm_id=item.farm_id,
            event_type=f"feed_item_{body.status}",
            payload={"item_id": item.id, "item_type": item.item_type, "source_tool": item.source_tool},
        )
    )
    db.commit()
    return {"item_id": item.id, "status": item.status}
