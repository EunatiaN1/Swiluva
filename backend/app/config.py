from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = os.getenv("APP_ENV", "development")  # development | staging | production
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./swiluva_dev.db")
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    inference_service_url: str = os.getenv("INFERENCE_SERVICE_URL", "http://inference:8001")
    jwt_secret: str = os.getenv("JWT_SECRET", "swiluva-dev-secret-change-in-prod")
    jwt_algorithm: str = "HS256"

    # Gemini integration constraints:
    # - Non-production: only free tier allowed
    # - Production: paid-tier key required, otherwise rejected & gracefully disabled
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_key_tier: str = os.getenv("GEMINI_KEY_TIER", "free")  # free | paid
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    gemini_budget_exhausted: bool = os.getenv("GEMINI_BUDGET_EXHAUSTED", "false").lower() == "true"

    # External gateways (optional in dev, configured in Oracle prod)
    whatsapp_api_token: str = os.getenv("WHATSAPP_API_TOKEN", "")
    whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    whatsapp_verify_token: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "swiluva-wa-verify")
    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    africas_talking_api_key: str = os.getenv("AFRICAS_TALKING_API_KEY", "")
    africas_talking_username: str = os.getenv("AFRICAS_TALKING_USERNAME", "sandbox")

    # Outbreak alert defaults
    outbreak_radius_km: float = float(os.getenv("OUTBREAK_RADIUS_KM", "5.0"))
    outbreak_window_days: int = int(os.getenv("OUTBREAK_WINDOW_DAYS", "7"))
    outbreak_min_reports: int = int(os.getenv("OUTBREAK_MIN_REPORTS", "3"))

    # Paths
    repo_root: Path = Path(__file__).resolve().parent.parent.parent

    @property
    def configs_dir(self) -> Path:
        # Works both in local repo layout (/repo/configs) and Docker (/app/configs)
        candidate = self.repo_root / "configs"
        if candidate.exists():
            return candidate
        return Path("/app/configs")


settings = Settings()
