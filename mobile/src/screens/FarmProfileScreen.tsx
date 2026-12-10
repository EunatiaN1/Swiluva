import React, { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { useLocalisation } from "../i18n/LocalisationContext";
import { apiFetch } from "../services/api";

export const FarmProfileScreen: React.FC<{ farmId: number }> = ({ farmId }) => {
  const { language, languages, setLanguage, t } = useLocalisation();
  const [farm, setFarm] = useState<any>(null);
  const [revenue, setRevenue] = useState("");
  const [yieldKg, setYieldKg] = useState("");

  const loadFarm = async () => {
    try {
      const data = await apiFetch(`/api/farms/${farmId}`);
      setFarm(data);
    } catch {}
  };

  useEffect(() => {
    loadFarm();
  }, [farmId]);

  const logHarvest = async (plotId: number) => {
    try {
      await apiFetch(`/api/farms/${farmId}/harvest`, {
        method: "POST",
        body: JSON.stringify({
          plot_id: plotId,
          season: "2026-Season",
          yield_kg: Number(yieldKg) || 0,
          revenue_local: Number(revenue) || 0,
        }),
      });
      setRevenue("");
      setYieldKg("");
      loadFarm();
    } catch {}
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>{t("nav.profile")}</Text>
      {farm ? (
        <View style={styles.card}>
          <Text style={styles.farmName}>{farm.name}</Text>
          <Text style={styles.meta}>{`${farm.village_name} • ${farm.total_area_ha} ha`}</Text>
        </View>
      ) : null}

      <View style={styles.card}>
        <Text style={styles.section}>{t("harvest.prompt_question")}</Text>
        <TextInput style={styles.input} value={yieldKg} onChangeText={setYieldKg} keyboardType="numeric" placeholder="kg" />
        <TextInput style={styles.input} value={revenue} onChangeText={setRevenue} keyboardType="numeric" placeholder={farm?.currency || "ZAR"} />
        {farm?.plots?.[0] ? (
          <TouchableOpacity style={styles.btn} onPress={() => logHarvest(farm.plots[0].id)}>
            <Text style={styles.btnText}>{t("harvest.save")}</Text>
          </TouchableOpacity>
        ) : null}
      </View>

      <View style={styles.card}>
        <Text style={styles.section}>{t("onboarding.select_language")}</Text>
        <View style={styles.langRow}>
          {languages.map((l) => (
            <TouchableOpacity
              key={l.code}
              style={[styles.langChip, language === l.code && styles.langChipActive]}
              onPress={() => setLanguage(l.code)}
            >
              <Text style={language === l.code ? styles.langActiveText : styles.langText}>{l.native_name}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { padding: 14, backgroundColor: "#F5F7F5", flexGrow: 1 },
  title: { fontSize: 22, fontWeight: "800", color: "#1B5E20", marginBottom: 12 },
  card: { backgroundColor: "#FFF", borderRadius: 12, padding: 14, marginBottom: 12, elevation: 1 },
  farmName: { fontSize: 18, fontWeight: "700", color: "#111" },
  meta: { fontSize: 13, color: "#555", marginTop: 4 },
  section: { fontSize: 15, fontWeight: "700", marginBottom: 8, color: "#111" },
  input: { minHeight: 48, borderWidth: 1, borderColor: "#CCC", borderRadius: 8, paddingHorizontal: 12, marginBottom: 8 },
  btn: { minHeight: 48, backgroundColor: "#1B5E20", borderRadius: 8, alignItems: "center", justifyContent: "center" },
  btnText: { color: "#FFF", fontWeight: "700" },
  langRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  langChip: { minHeight: 48, paddingHorizontal: 14, borderRadius: 8, backgroundColor: "#EEF2F6", justifyContent: "center" },
  langChipActive: { backgroundColor: "#1B5E20" },
  langText: { color: "#111", fontWeight: "600" },
  langActiveText: { color: "#FFF", fontWeight: "700" },
});
