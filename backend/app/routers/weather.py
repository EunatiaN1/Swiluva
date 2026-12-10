from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Farm
from app.services.weather_engine import get_latest_weather, refresh_weather_for_farm, serialize_weather

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("/{farm_id}")
def get_farm_weather(farm_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    snap = get_latest_weather(db, farm)
    return serialize_weather(db, farm, snap)


@router.post("/{farm_id}/refresh")
def refresh_farm_weather(farm_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    snap = refresh_weather_for_farm(db, farm)
    return serialize_weather(db, farm, snap)
