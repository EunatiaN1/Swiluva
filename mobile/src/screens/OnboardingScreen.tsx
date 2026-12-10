import React from "react";
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { useLocalisation } from "../i18n/LocalisationContext";

export const OnboardingScreen: React.FC<{ onComplete: () => void }> = ({ onComplete }) => {
  const { language, languages, setLanguage, t } = useLocalisation();

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>{t("app.name")}</Text>
      <Text style={styles.subtitle}>{t("onboarding.welcome")}</Text>

      <View style={styles.box}>
        <Text style={styles.sectionTitle}>{t("onboarding.select_language")}</Text>
        <View style={styles.langGrid}>
          {languages.map((lang) => (
            <TouchableOpacity
              key={lang.code}
              style={[styles.langBtn, language === lang.code && styles.langBtnActive]}
              onPress={() => setLanguage(lang.code)}
            >
              <Text style={[styles.langText, language === lang.code && styles.langTextActive]}>
                {lang.native_name}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      <View style={styles.box}>
        <Text style={styles.sectionTitle}>{`📷 ${t("onboarding.photo_tutorial_title")}`}</Text>
        <Text style={styles.body}>{t("onboarding.photo_tutorial_steps")}</Text>
        <Text style={styles.disclaimer}>{t("disclaimer.disease_screening")}</Text>
      </View>

      <TouchableOpacity style={styles.cta} onPress={onComplete}>
        <Text style={styles.ctaText}>{t("onboarding.get_started")}</Text>
      </TouchableOpacity>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { padding: 20, backgroundColor: "#F5F7F5", flexGrow: 1 },
  title: { fontSize: 30, fontWeight: "800", color: "#1B5E20", marginBottom: 6 },
  subtitle: { fontSize: 16, lineHeight: 22, color: "#222", marginBottom: 18 },
  box: { backgroundColor: "#FFF", borderRadius: 12, padding: 14, marginBottom: 14, elevation: 1 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 10, color: "#111" },
  langGrid: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  langBtn: {
    minHeight: 48,
    minWidth: "46%",
    borderRadius: 10,
    backgroundColor: "#EEF2F6",
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 12,
  },
  langBtnActive: { backgroundColor: "#1B5E20" },
  langText: { fontSize: 15, fontWeight: "600", color: "#111" },
  langTextActive: { color: "#FFF" },
  body: { fontSize: 14, lineHeight: 21, color: "#333", marginBottom: 8 },
  disclaimer: { fontSize: 12, color: "#8B0000", fontStyle: "italic" },
  cta: { minHeight: 54, borderRadius: 12, backgroundColor: "#1B5E20", alignItems: "center", justifyContent: "center", marginTop: 8 },
  ctaText: { color: "#FFF", fontSize: 16, fontWeight: "700" },
});
