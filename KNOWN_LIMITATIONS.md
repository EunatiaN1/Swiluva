# Swiluva — Known Limitations (MVP)

Swiluva is a unified climate and farm intelligence assistant designed for African farms and small farms. To protect farmer safety, crop health, and regulatory compliance, the following limitations are enforced in both product architecture and user-facing copy:

1. **Disease Screening Is Not a Laboratory Diagnosis**
   - The self-hosted MobileNetV3 / EfficientNet-Lite leaf classifier provides visual screening only (top-2 calibrated softmax labels).
   - Every screening output displays: *"This is not a laboratory diagnosis. Confirm with an extension officer before applying chemicals."*
   - Swiluva does not replace agricultural extension officers or accredited laboratory testing, and does not claim to eliminate food waste.

2. **Soil pH and NPK Cannot Be Determined from a Photograph**
   - Soil Analysis strictly requires manually entered measurements or uploaded laboratory test values. Photographs cannot measure soil chemistry.

3. **Not an Official Warning Authority**
   - Only national meteorological services (SAWS, KMD, INAM, NiMet, EMA, TMA) can issue official severe weather warnings.
   - Swiluva provides **supplementary farm-level risk information** and states this clearly on every hazard alert and heat map.

4. **Hazard Heat Maps Are Probabilistic**
   - Flood and drought heat maps represent **hazard likelihood and exposure** ("elevated risk", "monitor conditions"), never guaranteed predictions ("will flood"). Forecasts are limited to a 48-hour operational horizon.

5. **Xitsonga Voice Playback Fallback**
   - Standard on-device TTS is active for English, Swahili, French, Portuguese, isiZulu, and Sesotho. Because reliable on-device TTS is not universally available for Xitsonga (`ts`), Swiluva falls back to pre-recorded audio clips for the 20 most common recommendation types per MVP crop.

6. **Phase 2 Language Coverage**
   - All seven MVP languages (`en`, `sw`, `fr`, `pt`, `ts`, `zu`, `st`) are active globally from day one.
   - Nigerian local languages (Yoruba, Igbo, Hausa), Ethiopian local languages (Amharic, Oromo, Tigrinya), and Western Cape regional languages (Afrikaans, isiXhosa) are **Phase 2** additions requiring only translation table entries (and audio recordings where TTS is unavailable) — zero code changes.

7. **MVP Crop Disease Coverage**
   - Automated leaf disease screening covers **tomato** (early blight, yellow leaf curl virus) and **potato** (early blight, Verticillium wilt) at launch.
   - Western Cape winter grain and orchard crop disease models (wheat, barley, canola, deciduous fruit, wine grapes) are **Phase 2**, while all focus-country and Western Cape crops are supported in the Soil Analysis crop-suitability table from day one.

8. **Western Cape Drought Baseline Intentional Difference**
   - The Western Cape regional config (`ZA-WC`, nested under South Africa) intentionally calibrates drought thresholds (`SPI -1.2`, winter rainfall May–September baseline) to a Mediterranean winter-rainfall regime rather than South Africa's summer-rainfall national baseline.

9. **Optional AI Phrasing Boundary**
   - Google Gemini is optional and used strictly for natural-language phrasing and follow-up Q&A after explicit POPIA / data-protection consent. It never ranks feed items, classifies diseases, computes soil suitability, or decides hazard thresholds. If Gemini is unavailable, unconfigured, or declined, all core features work via deterministic templates.
