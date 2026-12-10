from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Country, Farm, HarvestRecord, Plot, Region
from app.services.country_config import get_effective_farm_config

router = APIRouter(prefix="/api/farms", tags=["farms"])


class HarvestCreateBody(BaseModel):
    plot_id: int
    season: str
    yield_kg: float
    revenue_local: float


@router.get("")
def list_farms(country_iso: str | None = None, region_code: str | None = None, db: Session = Depends(get_db)) -> dict[str, Any]:
    q = db.query(Farm)
    if country_iso:
        c = db.query(Country).filter(Country.iso_code == country_iso.upper()).first()
        if c:
            q = q.filter(Farm.country_id == c.id)
    if region_code:
        r = db.query(Region).filter(Region.region_code == region_code).first()
        if r:
            q = q.filter(Farm.region_id == r.id)

    farms = q.order_by(Farm.id.asc()).all()
    results = []
    for f in farms:
        country = db.get(Country, f.country_id)
        region = db.get(Region, f.region_id) if f.region_id else None
        plots = db.query(Plot).filter(Plot.farm_id == f.id).all()
        results.append({
            "id": f.id,
            "slug": f.slug,
            "name": f.name,
            "farm_type": f.farm_type,
            "country_iso": country.iso_code if country else None,
            "country_name": country.name if country else None,
            "region_code": region.region_code if region else None,
            "region_name": region.name if region else None,
            "centroid_lat": f.centroid_lat,
            "centroid_lon": f.centroid_lon,
            "total_area_ha": f.total_area_ha,
            "village_name": f.village_name,
            "hazard_profile": f.hazard_profile,
            "plots": [
                {
                    "id": p.id,
                    "crop_type": p.crop_type,
                    "area_ha": p.area_ha,
                    "planting_date": p.planting_date.isoformat(),
                    "harvested": p.harvested,
                    "notes": p.notes,
                }
                for p in plots
            ],
        })
    return {"farms": results, "total": len(results)}


@router.get("/{farm_id}")
def get_farm(farm_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    cfg = get_effective_farm_config(db, farm)
    plots = db.query(Plot).filter(Plot.farm_id == farm.id).all()
    harvests = (
        db.query(HarvestRecord)
        .join(Plot, HarvestRecord.plot_id == Plot.id)
        .filter(Plot.farm_id == farm.id)
        .order_by(HarvestRecord.recorded_at.desc())
        .all()
    )
    return {
        "id": farm.id,
        "slug": farm.slug,
        "name": farm.name,
        "farm_type": farm.farm_type,
        "village_name": farm.village_name,
        "total_area_ha": farm.total_area_ha,
        "centroid_lat": farm.centroid_lat,
        "centroid_lon": farm.centroid_lon,
        "boundary_geom": farm.boundary_geom,
        "currency": cfg.get("currency", "ZAR"),
        "currency_symbol": cfg.get("currency_symbol", "R"),
        "met_authority": cfg.get("met_authority"),
        "region_code": cfg.get("region_code"),
        "plots": [
            {
                "id": p.id,
                "crop_type": p.crop_type,
                "area_ha": p.area_ha,
                "planting_date": p.planting_date.isoformat(),
                "harvested": p.harvested,
                "notes": p.notes,
            }
            for p in plots
        ],
        "harvest_history": [
            {
                "id": h.id,
                "plot_id": h.plot_id,
                "season": h.season,
                "yield_kg": h.yield_kg,
                "revenue_local": h.revenue_local,
                "currency": h.currency,
                "recorded_at": h.recorded_at.isoformat() + "Z",
            }
            for h in harvests
        ],
    }


@router.post("/{farm_id}/harvest")
def log_harvest_revenue(farm_id: int, body: HarvestCreateBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    plot = db.get(Plot, body.plot_id)
    if not plot or plot.farm_id != farm.id:
        raise HTTPException(status_code=404, detail="Plot not found on this farm")

    cfg = get_effective_farm_config(db, farm)
    plot.harvested = True
    rec = HarvestRecord(
        plot_id=plot.id,
        season=body.season,
        yield_kg=body.yield_kg,
        revenue_local=body.revenue_local,
        currency=cfg.get("currency", "ZAR"),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    # Seasonal comparison summary
    all_records = (
        db.query(HarvestRecord)
        .join(Plot, HarvestRecord.plot_id == Plot.id)
        .filter(Plot.farm_id == farm.id)
        .order_by(HarvestRecord.recorded_at.asc())
        .all()
    )
    by_season: dict[str, float] = {}
    for r in all_records:
        by_season[r.season] = round(by_season.get(r.season, 0.0) + r.revenue_local, 2)

    return {
        "harvest_id": rec.id,
        "plot_id": plot.id,
        "season": rec.season,
        "yield_kg": rec.yield_kg,
        "revenue_local": rec.revenue_local,
        "currency": rec.currency,
        "seasonal_comparison": [{"season": s, "total_revenue": rev} for s, rev in by_season.items()],
    }
