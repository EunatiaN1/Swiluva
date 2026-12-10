"""
Step 4c: Distinct Hazard Heat Maps & Risk Engine.
Consumes ONLY the Shared Weather & Climate Engine + country/region thresholds.
Enforces:
  - Probabilistic language ("elevated risk", "monitor conditions", NEVER "will flood").
  - Farm-specific protective actions (move livestock, secure feed stores, harvest early, protect drainage).
  - Mandatory disclaimer that Swiluva is not an official warning authority.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.database import utcnow
from app.models import Farm, HazardZone
from app.services.country_config import get_effective_farm_config
from app.services.localisation import translate
from app.services.weather_engine import get_latest_weather


def _make_farm_zone_geojson(lat: float, lon: float, hazard_type: str, risk_level: str, scale: float = 0.015) -> dict[str, Any]:
    """Generate lightweight GeoJSON FeatureCollection (<2KB for fast 3G rendering on low-end Android)."""
    def box(dlat: float, dlon: float, r: float) -> list[list[float]]:
        return [
            [round(lon + dlon - r, 5), round(lat + dlat - r, 5)],
            [round(lon + dlon + r, 5), round(lat + dlat - r, 5)],
            [round(lon + dlon + r, 5), round(lat + dlat + r, 5)],
            [round(lon + dlon - r, 5), round(lat + dlat + r, 5)],
            [round(lon + dlon - r, 5), round(lat + dlat - r, 5)],
        ]

    # Outer farm exposure buffer + inner low-lying / stressed sub-zone
    outer_level = "moderate" if risk_level in ("high", "extreme") else "low"
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"zone": "farm_buffer", "hazard_type": hazard_type, "risk_level": outer_level},
                "geometry": {"type": "Polygon", "coordinates": [box(0.0, 0.0, scale * 1.4)]},
            },
            {
                "type": "Feature",
                "properties": {"zone": "primary_exposure", "hazard_type": hazard_type, "risk_level": risk_level},
                "geometry": {"type": "Polygon", "coordinates": [box(-0.002, 0.002, scale * 0.75)]},
            },
        ],
    }


def evaluate_farm_hazards(
    db: Session,
    farm: Farm,
    horizon_h: int = 0,
    language_code: str = "en",
    persist: bool = True,
) -> dict[str, Any]:
    """Evaluate flood and drought exposure for horizon 0h, 24h, or 48h."""
    horizon = horizon_h if horizon_h in (0, 24, 48) else 0
    snap = get_latest_weather(db, farm)
    cfg = get_effective_farm_config(db, farm)
    th = cfg.get("hazard_thresholds") or {}

    flood_24_th = float(th.get("flood_rain_24h_mm", 60.0))
    flood_72_th = float(th.get("flood_rain_72h_mm", 115.0))
    sw_th = float(th.get("flood_surface_water_change_pct", 16.0))
    drought_spi_th = float(th.get("drought_spi_threshold", -1.5))
    drought_sm_th = float(th.get("drought_soil_moisture_pct", 22.0))
    drought_ndvi_th = float(th.get("drought_ndvi_anomaly", -0.17))

    # Project rainfall across time slider (0h current, 24h forecast, 48h cumulative forecast)
    if horizon == 0:
        eff_rain = snap.rainfall_24h
        eff_cum = snap.rainfall_72h
    elif horizon == 24:
        eff_rain = snap.forecast_24h
        eff_cum = snap.rainfall_24h + snap.forecast_24h
    else:
        eff_rain = round((snap.forecast_24h + snap.forecast_72h) / 2.0, 1)
        eff_cum = snap.rainfall_24h + snap.forecast_72h

    # Flood risk classification (probabilistic exposure)
    flood_score = 0
    if eff_rain >= flood_24_th * 1.25 or eff_cum >= flood_72_th * 1.25:
        flood_score += 3
    elif eff_rain >= flood_24_th * 0.85 or eff_cum >= flood_72_th * 0.85:
        flood_score += 2
    elif eff_rain >= flood_24_th * 0.5:
        flood_score += 1
    if snap.surface_water_change_pct >= sw_th:
        flood_score += 1
    if snap.drainage_proximity_m <= 250.0:
        flood_score += 1

    if flood_score >= 4:
        flood_level = "extreme"
    elif flood_score == 3:
        flood_level = "high"
    elif flood_score == 2:
        flood_level = "moderate"
    else:
        flood_level = "low"

    flood_why = (
        f"Elevated flood likelihood driven by {eff_rain} mm rainfall ({horizon}h window, threshold {flood_24_th} mm), "
        f"Sentinel-1 surface water change of {snap.surface_water_change_pct}%, and {snap.drainage_proximity_m} m distance to drainage channel. "
        f"Monitor conditions closely."
    )
    flood_actions = [
        "Move livestock to higher ground away from low-lying riverbanks and drainage paths.",
        "Clear farm drainage channels and furrows around crop beds before heavy rain arrives.",
        "Elevate and waterproof seed, fertiliser, and animal feed stores.",
        "Harvest mature crops early where safely possible to reduce waterlogging losses.",
    ]

    # Drought risk classification
    drought_score = 0
    if snap.spi <= drought_spi_th:
        drought_score += 2
    elif snap.spi <= drought_spi_th * 0.7:
        drought_score += 1
    if snap.soil_moisture_pct <= drought_sm_th:
        drought_score += 2
    elif snap.soil_moisture_pct <= drought_sm_th + 8.0:
        drought_score += 1
    if snap.ndvi_anomaly <= drought_ndvi_th:
        drought_score += 1

    if drought_score >= 4:
        drought_level = "extreme"
    elif drought_score == 3:
        drought_level = "high"
    elif drought_score == 2:
        drought_level = "moderate"
    else:
        drought_level = "low"

    regime = th.get("rainfall_regime", "summer_rainfall")
    drought_why = (
        f"Drought exposure rated {drought_level} under {regime.replace('_', ' ')} baseline: "
        f"SMAP soil moisture at {snap.soil_moisture_pct}% (threshold {drought_sm_th}%), "
        f"SPI {snap.spi} (threshold {drought_spi_th}), Sentinel-2 NDVI anomaly {snap.ndvi_anomaly}. "
        f"Monitor conditions."
    )
    drought_actions = [
        "Apply dry grass or crop-residue mulch along crop rows to slow soil moisture evaporation.",
        "Prioritise early-morning drip or base watering for high-value plots.",
        "Reduce tillage to preserve remaining soil moisture and inspect livestock water troughs.",
    ]

    data_sources = ["CHIRPS", "Sentinel-1 SAR", "Sentinel-2 NDVI", "SMAP", "SRTM DEM", cfg.get("met_authority", "National Met")]

    flood_geo = _make_farm_zone_geojson(farm.centroid_lat, farm.centroid_lon, "flood", flood_level)
    drought_geo = _make_farm_zone_geojson(farm.centroid_lat, farm.centroid_lon, "drought", drought_level)

    if persist:
        for h_type, r_level, geo, why, acts in [
            ("flood", flood_level, flood_geo, flood_why, flood_actions),
            ("drought", drought_level, drought_geo, drought_why, drought_actions),
        ]:
            existing = (
                db.query(HazardZone)
                .filter(
                    HazardZone.farm_id == farm.id,
                    HazardZone.hazard_type == h_type,
                    HazardZone.forecast_horizon_h == horizon,
                )
                .first()
            )
            if existing:
                existing.risk_level = r_level
                existing.geometry = geo
                existing.why_explanation = why
                existing.protective_actions = acts
                existing.last_updated = utcnow()
                existing.data_sources_used = data_sources
            else:
                db.add(
                    HazardZone(
                        farm_id=farm.id,
                        hazard_type=h_type,
                        risk_level=r_level,
                        geometry=geo,
                        why_explanation=why,
                        protective_actions=acts,
                        forecast_horizon_h=horizon,
                        data_sources_used=data_sources,
                    )
                )
        db.commit()

    return {
        "farm_id": farm.id,
        "farm_name": farm.name,
        "centroid": {"lat": farm.centroid_lat, "lon": farm.centroid_lon},
        "forecast_horizon_h": horizon,
        "rainfall_regime": regime,
        "flood": {
            "risk_level": flood_level,
            "why_this_rating": flood_why,
            "protective_actions": flood_actions,
            "geojson": flood_geo,
        },
        "drought": {
            "risk_level": drought_level,
            "why_this_rating": drought_why,
            "protective_actions": drought_actions,
            "geojson": drought_geo,
        },
        "data_sources_used": data_sources,
        "last_updated": utcnow().isoformat() + "Z",
        "disclaimer_warning": translate(db, "disclaimer.not_official_warning", language_code),
        "disclaimer_probabilistic": translate(db, "disclaimer.heatmap_probabilistic", language_code),
        "source_tool": "hazard",
    }
