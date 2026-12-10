"""
Step 4b: Distinct Soil Analysis Rule Engine.
Hard constraint: Soil pH and NPK CANNOT be determined from a photograph.
Requires manual entry or uploaded lab report values.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import Country, Farm, Plot, SoilRecord
from app.services.country_config import get_effective_farm_config, load_crop_suitability_table
from app.services.localisation import translate


def analyze_soil(
    db: Session,
    farm: Farm,
    plot: Plot | None,
    ph: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    organic_matter: float = 2.0,
    source: str = "manual",
    lab_report_url: str | None = None,
    language_code: str = "en",
    save_record: bool = True,
) -> dict[str, Any]:
    if source not in ("manual", "lab_upload"):
        raise ValueError("Soil analysis requires manual entry or lab_upload; photo estimation is not permitted.")

    record_id = None
    if save_record and plot is not None:
        rec = SoilRecord(
            plot_id=plot.id,
            ph=ph,
            nitrogen=nitrogen,
            phosphorus=phosphorus,
            potassium=potassium,
            organic_matter=organic_matter,
            source=source,
            lab_report_url=lab_report_url,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        record_id = rec.id

    # pH classification
    if ph < 5.5:
        ph_status = "strongly_acidic"
    elif ph < 5.8:
        ph_status = "slightly_acidic"
    elif ph <= 7.2:
        ph_status = "optimal_neutral"
    else:
        ph_status = "alkaline"

    # Nutrient flags
    nutrient_flags = []
    amendments = []
    if ph < 5.5:
        nutrient_flags.append("low_ph_acidic")
        amendments.append("Apply agricultural lime (dolomitic or calcitic) 3–4 weeks before planting; confirm rate with local extension officer.")
    elif ph > 7.5:
        nutrient_flags.append("high_ph_alkaline")
        amendments.append("Incorporate well-rotted compost or elemental sulphur to gradually buffer high soil pH.")

    if nitrogen < 35:
        nutrient_flags.append("low_nitrogen")
        amendments.append("Apply split nitrogen top-dressing or incorporate legume residue / composted manure.")
    if phosphorus < 20:
        nutrient_flags.append("low_phosphorus")
        amendments.append("Band phosphorus fertiliser near the planting furrow at sowing.")
    if potassium < 120:
        nutrient_flags.append("low_potassium")
        amendments.append("Supplement potassium during flowering/fruiting or tuber bulking.")
    if organic_matter < 1.8:
        nutrient_flags.append("low_organic_matter")
        amendments.append("Add crop residue mulch or well-decomposed farmyard manure to build soil organic matter.")

    if not amendments:
        amendments.append("Soil fertility is balanced for primary crops. Maintain organic mulch and annual soil testing.")

    # Country & region specific crop-suitability ranking (returns 3–5 suitable crops)
    country = db.get(Country, farm.country_id)
    iso = country.iso_code if country else "ZA"
    eff_cfg = get_effective_farm_config(db, farm)
    region_code = eff_cfg.get("region_code")
    preferred_crops = set(eff_cfg.get("primary_crops") or [])

    all_crops = load_crop_suitability_table()
    candidates = []
    for c in all_crops:
        if region_code and region_code in (c.get("regions") or []):
            in_scope = True
            region_bonus = 25.0
        elif not region_code and iso in (c.get("countries") or []) and not (c.get("regions") or []):
            in_scope = True
            region_bonus = 10.0
        elif iso in (c.get("countries") or []):
            in_scope = True
            region_bonus = 5.0
        else:
            in_scope = False
            region_bonus = 0.0

        if not in_scope:
            continue

        # Score how well current soil matches FAO crop range
        score = 60.0 + region_bonus
        if c["ph_min"] <= ph <= c["ph_max"]:
            score += 20.0
        else:
            dist = min(abs(ph - c["ph_min"]), abs(ph - c["ph_max"]))
            score -= dist * 18.0

        if nitrogen >= c["nitrogen_min_ppm"]:
            score += 5.0
        if phosphorus >= c["phosphorus_min_ppm"]:
            score += 5.0
        if potassium >= c["potassium_min_ppm"]:
            score += 5.0
        if c["crop_type"] in preferred_crops:
            score += 8.0

        candidates.append({
            "crop_type": c["crop_type"],
            "suitability_score": round(max(0.0, min(100.0, score)), 1),
            "ph_range": f"{c['ph_min']}–{c['ph_max']}",
            "water_need": c["water_need"],
        })

    candidates.sort(key=lambda x: x["suitability_score"], reverse=True)
    suitable_crops = candidates[:5]

    return {
        "record_id": record_id,
        "farm_id": farm.id,
        "country_iso": iso,
        "region_code": region_code,
        "inputs": {
            "ph": ph,
            "nitrogen_ppm": nitrogen,
            "phosphorus_ppm": phosphorus,
            "potassium_ppm": potassium,
            "organic_matter_pct": organic_matter,
            "source": source,
        },
        "ph_status": ph_status,
        "nutrient_flags": nutrient_flags,
        "suitable_crops": suitable_crops,
        "amendments": amendments,
        "disclaimer": translate(db, "disclaimer.soil_no_photo", language_code),
        "source_tool": "soil",
    }
