import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";

const API_BASE = (import.meta as any).env?.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [lang, setLang] = useState("en");
  const [languages, setLanguages] = useState<any[]>([]);
  const [strings, setStrings] = useState<Record<string, string>>({});
  const [countryIso, setCountryIso] = useState("");
  const [regionCode, setRegionCode] = useState("");
  const [data, setData] = useState<any>(null);
  const [flood24, setFlood24] = useState("");
  const mapElRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);

  const t = (id: string) => strings[id] || id;

  useEffect(() => {
    fetch(`${API_BASE}/api/localisation/languages`)
      .then((r) => r.json())
      .then((d) => setLanguages(d.languages || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetch(`${API_BASE}/api/localisation/bundle/${lang}`)
      .then((r) => r.json())
      .then((d) => setStrings(d.strings || {}))
      .catch(() => {});
  }, [lang]);

  const loadDashboard = () => {
    const params = new URLSearchParams();
    if (countryIso) params.set("country_iso", countryIso);
    if (regionCode) params.set("region_code", regionCode);
    fetch(`${API_BASE}/api/admin/dashboard?${params.toString()}`)
      .then((r) => r.json())
      .then((d) => setData(d))
      .catch(() => {});
  };

  useEffect(() => {
    loadDashboard();
  }, [countryIso, regionCode]);

  useEffect(() => {
    if (!mapElRef.current || !data?.farms) return;
    if (!mapInstanceRef.current) {
      mapInstanceRef.current = L.map(mapElRef.current).setView([-12.0, 26.0], 3);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
      }).addTo(mapInstanceRef.current);
    }
    const map = mapInstanceRef.current;
    map.eachLayer((layer) => {
      if (layer instanceof L.CircleMarker) map.removeLayer(layer);
    });
    for (const f of data.farms) {
      const color = f.hazard_profile === "flood_prone" ? "#C62828" : f.hazard_profile.includes("drought") ? "#EF6C00" : "#1B5E20";
      L.circleMarker([f.centroid_lat, f.centroid_lon], { radius: 8, color, fillOpacity: 0.75 })
        .bindPopup(`${f.name} (${f.village_name})`)
        .addTo(map);
    }
  }, [data]);

  const exportCsv = () => {
    const params = new URLSearchParams();
    if (countryIso) params.set("country_iso", countryIso);
    if (regionCode) params.set("region_code", regionCode);
    window.open(`${API_BASE}/api/admin/export.csv?${params.toString()}`, "_blank");
  };

  const saveThreshold = async () => {
    if (!countryIso || !flood24) return;
    await fetch(`${API_BASE}/api/admin/thresholds`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        country_iso: countryIso,
        region_code: regionCode || null,
        flood_rain_24h_mm: Number(flood24),
      }),
    });
    setFlood24("");
    loadDashboard();
  };

  const flagScan = async (scanId: number, current: boolean) => {
    await fetch(`${API_BASE}/api/admin/scans/${scanId}/review`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ flagged_for_review: !current }),
    });
    loadDashboard();
  };

  return (
    <div className="layout">
      <header className="topbar">
        <h1>{t("admin.title")}</h1>
        <div className="controls">
          <select value={countryIso} onChange={(e) => { setCountryIso(e.target.value); setRegionCode(""); }}>
            <option value="">{t("admin.filter_country")}</option>
            {(data?.filters?.countries || []).map((c: any) => (
              <option key={c.iso_code} value={c.iso_code}>{`${c.name} (${c.iso_code})`}</option>
            ))}
          </select>

          <select value={regionCode} onChange={(e) => setRegionCode(e.target.value)}>
            <option value="">{t("admin.filter_region")}</option>
            {(data?.filters?.regions || []).map((r: any) => (
              <option key={r.region_code} value={r.region_code}>{`${r.name} (${r.region_code})`}</option>
            ))}
          </select>

          <select value={lang} onChange={(e) => setLang(e.target.value)}>
            {languages.map((l) => (
              <option key={l.code} value={l.code}>{l.native_name}</option>
            ))}
          </select>

          <button className="primary" onClick={exportCsv}>{t("admin.export_csv")}</button>
        </div>
      </header>

      <p className="disclaimer">{t("disclaimer.not_official_warning")}</p>

      {/* Single unified view — no module tabs */}
      <main className="grid">
        <section className="card wide">
          <h2>{t("admin.section_farms")}</h2>
          <div ref={mapElRef} className="map" />
        </section>

        <section className="card">
          <h2>{t("admin.section_feed")}</h2>
          {(data?.feed_items || []).slice(0, 12).map((it: any) => (
            <div key={it.id} className="row">
              <strong>{`[${it.item_type}] #${it.farm_id} (${it.priority_rank})`}</strong>
              <span>{it.reason}</span>
            </div>
          ))}
        </section>

        <section className="card">
          <h2>{t("admin.section_scans")}</h2>
          {(data?.scans || []).map((s: any) => (
            <div key={s.id} className="row">
              <span>{`#${s.id} ${s.crop_type} • ${s.model_label} (${Math.round(s.confidence * 100)}%)`}</span>
              <button onClick={() => flagScan(s.id, s.flagged_for_review)}>
                {s.flagged_for_review ? "🚩" : "✓"}
              </button>
            </div>
          ))}
        </section>

        <section className="card">
          <h2>{t("admin.section_thresholds")}</h2>
          <div className="threshold-bar">
            <input
              type="number"
              value={flood24}
              onChange={(e) => setFlood24(e.target.value)}
              placeholder="24h mm"
            />
            <button className="primary" onClick={saveThreshold}>{t("feed.done")}</button>
          </div>
          {(data?.hazard_zones || []).slice(0, 10).map((h: any) => (
            <div key={h.id} className="row">
              <strong>{`#${h.farm_id} ${h.hazard_type}: ${h.risk_level}`}</strong>
              <span>{h.why_explanation}</span>
            </div>
          ))}
        </section>

        <section className="card">
          <h2>{t("admin.section_conversations")}</h2>
          {(data?.anonymized_conversations || []).slice(0, 10).map((c: any) => (
            <div key={c.id} className="row">
              <strong>{`${c.anon_user_hash} (${c.role})`}</strong>
              <span>{c.text}</span>
            </div>
          ))}
        </section>

        <section className="card">
          <h2>{t("admin.section_alerts")}</h2>
          {(data?.outbreak_alerts || []).map((o: any) => (
            <div key={o.id} className="row">
              <strong>{`${o.village_name} • ${o.crop_type} • ${o.disease_label}`}</strong>
              <span>{`${o.report_count} / ${o.radius_km} km`}</span>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
