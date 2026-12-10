from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.localisation import get_translation_bundle, list_active_languages

router = APIRouter(prefix="/api/localisation", tags=["localisation"])


@router.get("/languages")
def get_languages(db: Session = Depends(get_db)) -> dict[str, Any]:
    """All 7 languages are globally active and selectable regardless of country."""
    return {"languages": list_active_languages(db)}


@router.get("/bundle/{language_code}")
def get_bundle(language_code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Full translation bundle for offline caching on Android and Web Admin."""
    return {
        "language_code": language_code,
        "strings": get_translation_bundle(db, language_code),
    }
