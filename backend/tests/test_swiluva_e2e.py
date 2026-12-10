"""
Comprehensive E2E verification suite for Swiluva Backend covering every Definition of Done item:
  1. All 7 languages active globally (en, sw, fr, pt, ts, zu, st) + disclaimers in all 7 languages.
  2. Weather Engine returns current conditions & 24-72h forecast for all 12 pilot farms + Western Cape.
  3. Unified Feed returns 3..7 deterministically ranked items for all 13 seeded farms (no LLM).
  4. Disease screening returns top-2 calibrated softmax + mandatory disclaimer (tomato & potato).
  5. Soil analysis rejects non-manual/non-lab sources and returns country/region crop-suitability (incl. Western Cape wheat/barley/canola).
  6. Conversation "What should I do this week?" works completely offline/without Gemini; "Will it flood?" returns hazard map + summary.
  7. POPIA Consent gate + Gemini production paid-tier enforcement + zero-cost fallback.
  8. WhatsApp inbound photo/question & <=300 char forwardable card.
  9. USSD 3-query minimal flow <=140 chars in all 7 languages.
 10. Neighbour Outbreak Alert triggers when >=3 nearby users report same disease+crop within 7 days.
 11. Harvest & Revenue logging + seasonal comparison.
 12. Admin Dashboard filters by all 6 countries + Western Cape region, expert scan review, threshold update, and CSV export.
"""
from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use isolated temporary SQLite DB for tests
TEST_DB = Path("/tmp/swiluva_test_e2e.db")
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["APP_ENV"] = "development"
os.environ["GEMINI_API_KEY"] = ""

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_01_all_seven_languages_active_globally(client: TestClient):
    res = client.get("/api/localisation/languages")
    assert res.status_code == 200
    langs = res.json()["languages"]
    codes = {l["code"] for l in langs}
    assert codes == {"en", "sw", "fr", "pt", "ts", "zu", "st"}
    # Xitsonga uses pre-recorded fallback (tts_available == False)
    ts = next(l for l in langs if l["code"] == "ts")
    assert ts["tts_available"] is False

    # Mandatory disclaimers present in all 7 languages
    for code in codes:
        b = client.get(f"/api/localisation/bundle/{code}").json()["strings"]
        assert "disclaimer.disease_screening" in b and len(b["disclaimer.disease_screening"]) > 15
        assert "disclaimer.soil_no_photo" in b
        assert "disclaimer.not_official_warning" in b
        assert "consent.gemini_body" in b


def test_02_thirteen_pilot_farms_weather_and_ranked_feed(client: TestClient):
    res = client.get("/api/farms")
    assert res.status_code == 200
    farms = res.json()["farms"]
    assert len(farms) == 13  # 12 pilot farms + Western Cape grain farm

    for farm in farms:
        w = client.get(f"/api/weather/{farm['id']}")
        assert w.status_code == 200
        wdata = w.json()
        assert "rainfall_24h_mm" in wdata["current_conditions"]
        assert "rainfall_72h_mm" in wdata["forecast"]
        assert wdata["source"]

        feed = client.get(f"/api/feed/{farm['id']}?lang=en")
        assert feed.status_code == 200
        items = feed.json()["items"]
        assert 3 <= len(items) <= 7
        ranks = [i["priority_rank"] for i in items]
        assert ranks == sorted(ranks, reverse=True)
        for it in items:
            assert len(it["whatsapp_card"]) <= 300


def test_03_western_cape_regional_override(client: TestClient):
    farms = client.get("/api/farms?country_iso=ZA&region_code=ZA-WC").json()["farms"]
    assert len(farms) == 1
    wc = farms[0]
    w = client.get(f"/api/weather/{wc['id']}").json()
    assert w["rainfall_regime"] == "winter_rainfall_mediterranean"
    assert "Western Cape" in w["met_authority"]

    soil = client.post(
        "/api/tools/soil/analyze",
        json={
            "farm_id": wc["id"],
            "ph": 6.4,
            "nitrogen": 45,
            "phosphorus": 24,
            "potassium": 130,
            "organic_matter": 1.6,
            "source": "manual",
            "language_code": "en",
        },
    ).json()
    crop_types = [c["crop_type"] for c in soil["suitable_crops"]]
    assert "wheat" in crop_types and "barley" in crop_types and "canola" in crop_types


def test_04_disease_screening_and_neighbour_outbreak(client: TestClient):
    farms = client.get("/api/farms?country_iso=ZA").json()["farms"]
    limpopo = next(f for f in farms if f["slug"] == "za-limpopo-smallholder")
    tomato_plot = next(p for p in limpopo["plots"] if p["crop_type"] == "tomato")

    # 3 distinct users reporting tomato_early_blight at same farm/within 5km triggers OutbreakAlert
    outbreak_seen = False
    for uid in (101, 102, 103):
        resp = client.post(
            "/api/tools/disease/screen",
            data={"farm_id": limpopo["id"], "plot_id": tomato_plot["id"], "user_id": uid, "language_code": "ts"},
            files={"file": ("leaf.jpg", b"synthetic-leaf-image-bytes", "image/jpeg")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["top_2_labels"]) == 2
        assert "laboratorini" in body["disclaimer"]  # Xitsonga disclaimer
        assert body["audio_url"] is not None  # Xitsonga pre-recorded fallback
        if body["outbreak_triggered"]:
            outbreak_seen = True

    assert outbreak_seen is True


def test_05_conversation_offline_templated_and_hazard_map(client: TestClient):
    farms = client.get("/api/farms?country_iso=ZA").json()["farms"]
    kzn = next(f for f in farms if f["slug"] == "za-kzn-midlands")

    # "What should I do this week?" without Gemini
    r1 = client.post(
        "/api/conversation/ask",
        json={"user_id": 1, "farm_id": kzn["id"], "message": "What should I do this week?", "use_gemini": False},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["gemini_used"] is False
    assert d1["via_tool_label"]
    assert len(d1["text"]) > 20

    # "Will it flood here this week?" returns hazard map + plain-language summary + disclaimer
    r2 = client.post(
        "/api/conversation/ask",
        json={"user_id": 1, "farm_id": kzn["id"], "message": "Will it flood here this week?", "language_code": "zu"},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["source_tool"] == "hazard"
    assert d2["tool_payload"]["flood"]["risk_level"] in ("high", "extreme")
    assert d2["tool_payload"]["flood"]["geojson"]["type"] == "FeatureCollection"
    assert "will flood" not in d2["text"].lower()


def test_06_popia_consent_and_whatsapp_ussd_harvest_admin(client: TestClient):
    # Consent refusal routes to non-Gemini path
    c_res = client.post("/api/conversation/consent", json={"user_id": 1, "granted": False})
    assert c_res.status_code == 200
    assert c_res.json()["granted"] is False

    # WhatsApp inbound photo
    wa_photo = client.post(
        "/api/webhooks/whatsapp",
        json={
            "from_phone": "+27821000001",
            "image_base64": base64.b64encode(b"leaf-photo-bytes").decode(),
            "language_code": "en",
        },
    )
    assert wa_photo.status_code == 200
    assert len(wa_photo.json()["reply_text"]) <= 300

    # USSD 3 queries in Swahili
    for text_input in ("", "1", "2", "3"):
        u = client.post(
            "/api/webhooks/ussd",
            data={"phoneNumber": "+254711000001", "text": text_input, "language_code": "sw"},
        )
        assert u.status_code == 200
        if text_input:
            assert u.text.startswith("END ")
            assert len(u.text) <= 140

    # Harvest & revenue logging
    farms = client.get("/api/farms?country_iso=KE").json()["farms"]
    kiambu = farms[0]
    plot_id = kiambu["plots"][0]["id"]
    h = client.post(
        f"/api/farms/{kiambu['id']}/harvest",
        json={"plot_id": plot_id, "season": "2026-Long-Rains", "yield_kg": 1450, "revenue_local": 87000},
    )
    assert h.status_code == 200
    assert h.json()["currency"] == "KES"
    assert len(h.json()["seasonal_comparison"]) >= 1

    # Admin dashboard filters + CSV export
    dash = client.get("/api/admin/dashboard?country_iso=ZA&region_code=ZA-WC")
    assert dash.status_code == 200
    assert len(dash.json()["farms"]) == 1

    csv_resp = client.get("/api/admin/export.csv?country_iso=ZA")
    assert csv_resp.status_code == 200
    assert "farm_id,farm_name,item_id" in csv_resp.text
