# Swiluva — Unified Climate Intelligence Assistant for African Farms

Swiluva is a unified AI assistant for farms and small farms across six African focus countries (**South Africa**, **Kenya**, **Mozambique**, **Nigeria**, **Ethiopia**, **Tanzania**) plus the **Western Cape** winter-rainfall region. Farmers see one ranked weekly feed (**"Your Farm This Week"**) and one voice-first conversation surface (**"Ask Swiluva"**), while the underlying engines (Weather & Climate, Disease Classifier, Soil Rule Engine, Hazard Engine) remain distinct, testable microservices.

## Architecture Overview

- `configs/` — Country configs (`ZA`, `KE`, `MZ`, `NG`, `ET`, `TZ` + nested `ZA-WC` Western Cape), 7-language translation seed (`en`, `sw`, `fr`, `pt`, `ts`, `zu`, `st`), FAO crop-suitability table, and 13 seeded pilot farms.
- `backend/` — FastAPI + PostgreSQL/PostGIS + TimescaleDB + Redis. Rules-first Feed Engine (<= 7 items), Weather Engine, Soil Service, Hazard Service, Outbreak Service, Conversation Orchestrator, WhatsApp Cloud API, Africa's Talking USSD, Admin API, and strict Gemini Proxy.
- `inference/` — Separate lightweight Disease Classifier microservice (MobileNetV3-Small / EfficientNet-Lite, calibrated top-2 softmax for tomato & potato).
- `mobile/` — React Native (Expo) Android-first app (Android 8+, 2GB RAM, offline cached feed, voice playback, 1-tap WhatsApp cards, zero hardcoded UI strings).
- `web-admin/` — Single-view React + Leaflet operations dashboard (no module tabs, country & Western Cape region filtering, scan expert review, threshold editor, CSV export).
- `deploy/` — Oracle Cloud Always Free ARM64 (`docker-compose.yml`, Nginx SSL, systemd timers, idle-prevention cron, daily backups).

## Quick Start (Local Development & Tests)

```bash
# 1. Verify zero hardcoded UI strings in mobile & web
python3 scripts/check_no_hardcoded_strings.py

# 2. Install backend deps and run E2E test suite
pip install -r backend/requirements.txt
pytest backend/tests/test_swiluva_e2e.py -v

# 3. Start backend API locally (auto-seeds all 7 languages, 6 countries, Western Cape, 13 pilot farms)
cd backend && uvicorn app.main:app --reload --port 8000

# 4. Start separate disease classifier microservice
cd inference && uvicorn main:app --reload --port 8001

# 5. Start Web Admin dashboard
cd web-admin && npm install && npm run dev

# 6. Build Android APK (Expo EAS)
cd mobile && npm install && npm run build:apk
```

---

## Operations & Extension Guides

### 1. Adding a New Country Config (Zero Code Changes)
Create a new JSON file in `configs/countries/<ISO>.json` (e.g., `UG.json`) following the schema in `configs/countries/KE.json` (ISO code, phone format, currency, met authority, weather source priorities, USSD gateway, hazard thresholds, primary crops). Restart the backend or run `python3 scripts/seed_all.py`.

### 2. Adding a New Region Config (Zero Code Changes)
Nest a region object under `"regions"` inside the parent country file (see `"western_cape"` in `configs/countries/ZA.json`) with `region_code`, `met_authority`, `weather_source_priorities`, `hazard_thresholds`, and `primary_crops`. Run `python3 scripts/seed_all.py`.

### 3. Adding a Pilot Farm
Add an entry to `configs/seeds/pilot_farms_seed.json` (slug, country_iso, optional region_code, coordinates, plots, initial soil) and run `python3 scripts/seed_all.py`.

### 4. Retraining the Disease Classifier Model
1. Export expert-reviewed scans via `GET /api/admin/export.csv` and the `scans` table (`expert_label IS NOT NULL`).
2. Fine-tune MobileNetV3-Small or EfficientNet-Lite on tomato (`tomato_early_blight`, `tomato_leaf_curl_virus`, `tomato_healthy`) and potato (`potato_early_blight`, `potato_verticillium_wilt`, `potato_healthy`).
3. Calibrate softmax temperature (`SOFTMAX_TEMPERATURE`) on a held-out validation split and deploy updated weights to the `inference` container.

### 5. Updating Hazard Thresholds
- Via Admin Dashboard UI: select country/region, enter updated threshold, click Save (`PATCH /api/admin/thresholds`).
- Via config file: edit `hazard_thresholds` in `configs/countries/<ISO>.json` and re-run `scripts/seed_all.py`.

### 6. Updating Weather Data Sources
Edit `weather_source_priorities` in `configs/countries/<ISO>.json` (Africa-first sources only: Digital Earth Africa, Copernicus Sentinel-1/2, CHIRPS, SMAP, SRTM, National Met). Update `scripts/jobs/run_scheduled_pipeline.py` to pull daily pre-processed GeoJSON exports from Google Earth Engine Community tier or Digital Earth Africa Sandbox.

### 7. Configuring Gemini Paid-Tier Key
Set `GEMINI_API_KEY` and `GEMINI_KEY_TIER=paid` in `.env` for `APP_ENV=production`. In non-production (`development`/`staging`), only `GEMINI_KEY_TIER=free` is permitted. If the key is blank or `GEMINI_BUDGET_EXHAUSTED=true`, the proxy automatically disables Gemini and serves complete templated responses at zero cost.

### 8. Configuring WhatsApp Business Cloud API & Africa's Talking USSD
- Set `WHATSAPP_API_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN` in `.env` and register webhook `https://api.swiluva.org/api/webhooks/whatsapp`.
- Set `AFRICAS_TALKING_API_KEY`, `AFRICAS_TALKING_USERNAME` in `.env`, configure per-country short codes in `configs/countries/*.json`, and register callback `https://api.swiluva.org/api/webhooks/ussd`.

### 9. Adding a New Language (Zero Code Changes)
1. Add the language record to `languages` in `configs/seeds/translations_seed.json` (set `tts_available: false` if on-device TTS is unavailable).
2. Add translated rows to `translations` and `recommendation_templates` (and place pre-recorded MP3s under `/static/audio/<code>/` if `tts_available: false`).
3. Run `python3 scripts/seed_all.py`. The language immediately appears in the global picker for all users.

### 10. Adding a New Feed Item Type
Add a template key (`feed_tpl.<new_type>`) in `configs/seeds/translations_seed.json` across all languages, then emit a `FeedItem` with deterministic `compute_priority_rank(...)` in `backend/app/services/feed_engine.py`.

### 11. Adding a New Assistant Intent
Add keyword routing in `_detect_intent()` and a templated handler branch in `backend/app/services/conversation_orchestrator.py`, plus localised response templates in `configs/seeds/translations_seed.json`.

### 12. Deploying to Oracle Cloud Always Free (ARM64)
Follow the full runbook in [deploy/ORACLE_CLOUD_DEPLOYMENT.md](deploy/ORACLE_CLOUD_DEPLOYMENT.md).

### 13. Exporting Per-Country & Per-Farm Evaluation Data
Use the Admin Dashboard **"Export CSV"** button or call:
- Per country: `GET /api/admin/export.csv?country_iso=ZA`
- Per region: `GET /api/admin/export.csv?country_iso=ZA&region_code=ZA-WC`
- Per pilot farm: `GET /api/admin/export.csv?farm_id=1`

### 14. Known Limitations
See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).
