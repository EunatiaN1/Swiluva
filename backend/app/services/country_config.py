"""
Country & Region Config Loader (country-agnostic from day one).
Adding a 7th African country requires only dropping a new JSON file in configs/countries/.
Adding a new region requires only nesting it under "regions" in that country's JSON file.
"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Country, Farm, Region


def load_all_country_configs_from_disk() -> list[dict[str, Any]]:
    countries_dir = settings.configs_dir / "countries"
    configs = []
    for path in sorted(countries_dir.glob("*.json")):
        configs.append(json.loads(path.read_text(encoding="utf-8")))
    return configs


def sync_countries_and_regions(db: Session) -> dict[str, int]:
    """Upsert all country and nested region configs from configs/countries/*.json."""
    countries_synced = 0
    regions_synced = 0
    for cfg in load_all_country_configs_from_disk():
        iso = cfg["iso_code"]
        country = db.query(Country).filter(Country.iso_code == iso).first()
        if not country:
            country = Country(name=cfg["name"], iso_code=iso, config_json=cfg)
            db.add(country)
            db.flush()
            countries_synced += 1
        else:
            country.name = cfg["name"]
            country.config_json = cfg

        for _reg_key, reg_cfg in (cfg.get("regions") or {}).items():
            reg_code = reg_cfg["region_code"]
            region = db.query(Region).filter(Region.region_code == reg_code).first()
            if not region:
                region = Region(
                    country_id=country.id,
                    region_code=reg_code,
                    name=reg_cfg["name"],
                    config_json=reg_cfg,
                )
                db.add(region)
                regions_synced += 1
            else:
                region.name = reg_cfg["name"]
                region.config_json = reg_cfg

    db.commit()
    return {"countries_synced": countries_synced, "regions_synced": regions_synced}


def get_effective_farm_config(db: Session, farm: Farm) -> dict[str, Any]:
    """Merge country config with optional region overrides (e.g., Western Cape under ZA)."""
    country = db.get(Country, farm.country_id)
    base = dict(country.config_json or {}) if country else {}
    if farm.region_id:
        region = db.get(Region, farm.region_id)
        if region and region.config_json:
            reg_cfg = region.config_json
            merged = dict(base)
            for key in ("met_authority", "weather_source_priorities", "primary_crops", "notes"):
                if key in reg_cfg:
                    merged[key] = reg_cfg[key]
            if "hazard_thresholds" in reg_cfg:
                merged_thresh = dict(base.get("hazard_thresholds") or {})
                merged_thresh.update(reg_cfg["hazard_thresholds"])
                merged["hazard_thresholds"] = merged_thresh
            merged["region_code"] = region.region_code
            merged["region_name"] = region.name
            return merged
    base["region_code"] = None
    base["region_name"] = None
    return base


def load_crop_suitability_table() -> list[dict[str, Any]]:
    path = settings.configs_dir / "seeds" / "crop_suitability_seed.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["crops"]
