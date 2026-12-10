from __future__ import annotations

from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Country(Base):
    __tablename__ = "countries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    iso_code = Column(String(8), unique=True, nullable=False, index=True)
    config_json = Column(JSON, nullable=False, default=dict)

    regions = relationship("Region", back_populates="country")
    farms = relationship("Farm", back_populates="country")


class Region(Base):
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False, index=True)
    region_code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    config_json = Column(JSON, nullable=False, default=dict)

    country = relationship("Country", back_populates="regions")
    farms = relationship("Farm", back_populates="region")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(32), unique=True, nullable=False, index=True)
    display_name = Column(String(120), nullable=True)
    role = Column(String(32), nullable=False, default="farm_manager")  # farm_manager | agri_worker
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=True)
    preferred_language = Column(String(8), nullable=False, default="en")
    device_group_id = Column(String(64), nullable=True, index=True)  # shared-device multi-profile support
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False, index=True)
    region_id = Column(Integer, ForeignKey("regions.id"), nullable=True, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    name = Column(String(180), nullable=False)
    farm_type = Column(String(32), nullable=False, default="smallholder")  # commercial | smallholder | mixed
    centroid_lat = Column(Float, nullable=False)
    centroid_lon = Column(Float, nullable=False)
    boundary_geom = Column(JSON, nullable=True)  # GeoJSON Polygon (mirrored to PostGIS geometry in prod)
    total_area_ha = Column(Float, nullable=False, default=1.0)
    village_name = Column(String(120), nullable=False)
    hazard_profile = Column(String(64), nullable=False, default="normal_humid")

    country = relationship("Country", back_populates="farms")
    region = relationship("Region", back_populates="farms")
    plots = relationship("Plot", back_populates="farm")


# --- Localisation ---
class Language(Base):
    __tablename__ = "languages"

    code = Column(String(8), primary_key=True)
    name = Column(String(64), nullable=False)
    native_name = Column(String(64), nullable=False)
    tts_available = Column(Boolean, nullable=False, default=True)
    active = Column(Boolean, nullable=False, default=True)


class Translation(Base):
    __tablename__ = "translations"
    __table_args__ = (UniqueConstraint("string_id", "language_code", name="uq_translation_key"),)

    id = Column(Integer, primary_key=True, index=True)
    string_id = Column(String(128), nullable=False, index=True)
    language_code = Column(String(8), ForeignKey("languages.code"), nullable=False, index=True)
    text = Column(Text, nullable=False)


class RecommendationTemplate(Base):
    __tablename__ = "recommendation_templates"
    __table_args__ = (UniqueConstraint("template_id", "language_code", name="uq_rec_tpl_lang"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(String(128), nullable=False, index=True)
    crop_type = Column(String(64), nullable=False, index=True)
    recommendation_type = Column(String(64), nullable=False, index=True)
    language_code = Column(String(8), ForeignKey("languages.code"), nullable=False, index=True)
    text = Column(Text, nullable=False)
    audio_url = Column(String(256), nullable=True)


# --- Weather ---
class WeatherSnapshot(Base):
    __tablename__ = "weather_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    rainfall_24h = Column(Float, nullable=False)
    rainfall_72h = Column(Float, nullable=False)
    rainfall_7d = Column(Float, nullable=False)
    forecast_24h = Column(Float, nullable=False)
    forecast_72h = Column(Float, nullable=False)
    temperature_c = Column(Float, nullable=False, default=24.0)
    soil_moisture_pct = Column(Float, nullable=False)
    ndvi_anomaly = Column(Float, nullable=False)
    spi = Column(Float, nullable=False)
    surface_water_change_pct = Column(Float, nullable=False, default=2.0)
    elevation_m = Column(Float, nullable=False, default=950.0)
    drainage_proximity_m = Column(Float, nullable=False, default=450.0)
    source = Column(String(128), nullable=False)
    forecast_text = Column(Text, nullable=True)
    captured_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


# --- Farm Profile ---
class Plot(Base):
    __tablename__ = "plots"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    crop_type = Column(String(64), nullable=False, index=True)
    planting_date = Column(Date, nullable=False)
    area_ha = Column(Float, nullable=False)
    notes = Column(Text, nullable=True)
    harvested = Column(Boolean, nullable=False, default=False)

    farm = relationship("Farm", back_populates="plots")


class SoilRecord(Base):
    __tablename__ = "soil_records"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False, index=True)
    ph = Column(Float, nullable=False)
    nitrogen = Column(Float, nullable=False)
    phosphorus = Column(Float, nullable=False)
    potassium = Column(Float, nullable=False)
    organic_matter = Column(Float, nullable=False, default=2.0)
    source = Column(String(32), nullable=False, default="manual")  # manual | lab_upload
    lab_report_url = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Scan(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    crop_type = Column(String(64), nullable=False)
    image_url = Column(String(256), nullable=False)
    model_label = Column(String(128), nullable=False)
    confidence = Column(Float, nullable=False)
    top_2_json = Column(JSON, nullable=True)
    urgency = Column(String(32), nullable=False, default="medium")
    gemini_used = Column(Boolean, nullable=False, default=False)
    flagged_for_review = Column(Boolean, nullable=False, default=False)
    expert_label = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    synced = Column(Boolean, nullable=False, default=True)


class HarvestRecord(Base):
    __tablename__ = "harvest_records"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False, index=True)
    season = Column(String(64), nullable=False)
    yield_kg = Column(Float, nullable=False)
    revenue_local = Column(Float, nullable=False)
    currency = Column(String(16), nullable=False, default="ZAR")
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# --- Unified Assistant Feed (single source of truth) ---
class FeedItem(Base):
    __tablename__ = "feed_items"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    item_type = Column(String(32), nullable=False)  # action | alert | advice | insight
    priority_rank = Column(Float, nullable=False, default=0.0, index=True)
    template_id = Column(String(128), nullable=False)
    template_params = Column(JSON, nullable=False, default=dict)
    reason = Column(Text, nullable=False)
    due_date = Column(Date, nullable=True)
    status = Column(String(32), nullable=False, default="pending")  # pending | done | dismissed
    source_tool = Column(String(32), nullable=False)  # disease | soil | weather | hazard
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)


class OutbreakAlert(Base):
    __tablename__ = "outbreak_alerts"

    id = Column(Integer, primary_key=True, index=True)
    village_name = Column(String(120), nullable=False)
    district = Column(String(120), nullable=False)
    crop_type = Column(String(64), nullable=False)
    disease_label = Column(String(128), nullable=False)
    report_count = Column(Integer, nullable=False)
    radius_km = Column(Float, nullable=False, default=5.0)
    center_lat = Column(Float, nullable=False)
    center_lon = Column(Float, nullable=False)
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# --- Hazard Zones (tool-level, surfaced through feed) ---
class HazardZone(Base):
    __tablename__ = "hazard_zones"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    hazard_type = Column(String(32), nullable=False)  # flood | drought
    risk_level = Column(String(32), nullable=False)  # low | moderate | high | extreme
    geometry = Column(JSON, nullable=False)  # GeoJSON FeatureCollection
    why_explanation = Column(Text, nullable=False)
    protective_actions = Column(JSON, nullable=False, default=list)
    forecast_horizon_h = Column(Integer, nullable=False, default=0)  # 0 | 24 | 48
    last_updated = Column(DateTime, default=datetime.utcnow, nullable=False)
    data_sources_used = Column(JSON, nullable=False, default=list)


# --- Conversation ---
class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user | assistant
    text_local = Column(Text, nullable=False)
    audio_url = Column(String(256), nullable=True)
    source_tool = Column(String(32), nullable=True)  # disease | soil | hazard | weather | None
    gemini_used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# --- Adoption, Consent & Measurement Hooks ---
class ConsentLog(Base):
    __tablename__ = "consent_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    consent_type = Column(String(64), nullable=False, default="gemini_processing")
    granted = Column(Boolean, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=True, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    payload = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class GeminiCallMetric(Base):
    __tablename__ = "gemini_call_metrics"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    success = Column(Boolean, nullable=False)
    latency_ms = Column(Float, nullable=False)
    reason = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
