from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Farm, Plot
from app.services.disease_service import screen_leaf_photo
from app.services.hazard_service import evaluate_farm_hazards
from app.services.soil_service import analyze_soil

router = APIRouter(prefix="/api/tools", tags=["tools"])


class SoilAnalyzeBody(BaseModel):
    farm_id: int
    plot_id: int | None = None
    ph: float
    nitrogen: float
    phosphorus: float
    potassium: float
    organic_matter: float = 2.0
    source: str = "manual"  # manual | lab_upload
    lab_report_url: str | None = None
    language_code: str = "en"


@router.post("/disease/screen")
async def disease_screen(
    farm_id: int = Form(...),
    plot_id: int = Form(...),
    user_id: int | None = Form(None),
    language_code: str = Form("en"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    plot = db.get(Plot, plot_id)
    if not farm or not plot or plot.farm_id != farm.id:
        raise HTTPException(status_code=404, detail="Farm or plot not found")

    image_bytes = await file.read()
    try:
        return screen_leaf_photo(
            db,
            farm=farm,
            plot=plot,
            image_bytes=image_bytes,
            filename=file.filename or "leaf.jpg",
            user_id=user_id,
            language_code=language_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/soil/analyze")
def soil_analyze(body: SoilAnalyzeBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, body.farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    plot = db.get(Plot, body.plot_id) if body.plot_id else db.query(Plot).filter(Plot.farm_id == farm.id).first()
    try:
        return analyze_soil(
            db,
            farm=farm,
            plot=plot,
            ph=body.ph,
            nitrogen=body.nitrogen,
            phosphorus=body.phosphorus,
            potassium=body.potassium,
            organic_matter=body.organic_matter,
            source=body.source,
            lab_report_url=body.lab_report_url,
            language_code=body.language_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/hazard/{farm_id}")
def get_hazard_heatmap(
    farm_id: int,
    horizon_h: int = 0,
    lang: str = "en",
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return evaluate_farm_hazards(db, farm=farm, horizon_h=horizon_h, language_code=lang, persist=True)
