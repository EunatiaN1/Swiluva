"""
Idempotent database seeder for Swiluva:
  1. Localisation (7 languages, UI/feed/conv/WhatsApp/USSD strings, 40 crop recommendation templates)
  2. Country & Region configs (6 focus countries + Western Cape under South Africa)
  3. 12 Pilot Farms + Western Cape grain farm (13 total) with plots, soil, weather, hazard zones, and unified feed.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Country, Farm, Plot, Region, SoilRecord, User
from app.services.country_config import sync_countries_and_regions
from app.services.feed_engine import regenerate_feed_for_farm
from app.services.localisation import seed_localisation
from app.services.weather_engine import refresh_weather_for_farm


def _farm_polygon(lat: float, lon: float, half_deg: float = 0.008) -> dict:
    return {
        "type": "Polygon",
        "coordinates": [[
            [round(lon - half_deg, 5), round(lat - half_deg, 5)],
            [round(lon + half_deg, 5), round(lat - half_deg, 5)],
            [round(lon + half_deg, 5), round(lat + half_deg, 5)],
            [round(lon - half_deg, 5), round(lat + half_deg, 5)],
            [round(lon - half_deg, 5), round(lat - half_deg, 5)],
        ]],
    }


def seed_all(db: Session) -> dict:
    loc_stats = seed_localisation(db)
    cfg_stats = sync_countries_and_regions(db)

    seed_path = settings.configs_dir / "seeds" / "pilot_farms_seed.json"
    data = json.loads(seed_path.read_text(encoding="utf-8"))

    farms_created = 0
    for item in data["pilot_farms"]:
        existing = db.query(Farm).filter(Farm.slug == item["slug"]).first()
        if existing:
            continue

        country = db.query(Country).filter(Country.iso_code == item["country_iso"]).first()
        if not country:
            continue
        region = None
        if item.get("region_code"):
            region = db.query(Region).filter(Region.region_code == item["region_code"]).first()

        user = db.query(User).filter(User.phone == item["default_phone"]).first()
        if not user:
            user = User(
                phone=item["default_phone"],
                display_name=f"{item['name']} Manager",
                role="farm_manager",
                country_id=country.id,
                region_id=region.id if region else None,
                preferred_language=item.get("default_language", "en"),
                device_group_id=f"device-{item['slug']}",
            )
            db.add(user)
            db.flush()

        farm = Farm(
            slug=item["slug"],
            country_id=country.id,
            region_id=region.id if region else None,
            owner_user_id=user.id,
            name=item["name"],
            farm_type=item["farm_type"],
            centroid_lat=item["centroid_lat"],
            centroid_lon=item["centroid_lon"],
            boundary_geom=_farm_polygon(item["centroid_lat"], item["centroid_lon"]),
            total_area_ha=item["total_area_ha"],
            village_name=item["village_name"],
            hazard_profile=item["hazard_profile"],
        )
        db.add(farm)
        db.flush()

        first_plot = None
        for p in item["plots"]:
            plot = Plot(
                farm_id=farm.id,
                crop_type=p["crop_type"],
                planting_date=date.today() - timedelta(days=int(p.get("planting_days_ago", 40))),
                area_ha=p["area_ha"],
                notes=p.get("notes"),
            )
            db.add(plot)
            db.flush()
            if first_plot is None:
                first_plot = plot

        if first_plot and item.get("initial_soil"):
            s = item["initial_soil"]
            db.add(
                SoilRecord(
                    plot_id=first_plot.id,
                    ph=s["ph"],
                    nitrogen=s["nitrogen"],
                    phosphorus=s["phosphorus"],
                    potassium=s["potassium"],
                    organic_matter=s.get("organic_matter", 2.0),
                    source="manual",
                )
            )

        db.commit()
        refresh_weather_for_farm(db, farm)
        regenerate_feed_for_farm(db, farm)
        farms_created += 1

    return {
        "localisation": loc_stats,
        "countries": cfg_stats,
        "pilot_farms_created": farms_created,
    }
