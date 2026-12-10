import React, { useState } from "react";
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { LocalisationProvider, useLocalisation } from "./src/i18n/LocalisationContext";
import { AskSwiluvaScreen } from "./src/screens/AskSwiluvaScreen";
import { FarmProfileScreen } from "./src/screens/FarmProfileScreen";
import { HomeFeedScreen } from "./src/screens/HomeFeedScreen";
import { OnboardingScreen } from "./src/screens/OnboardingScreen";

const MainShell: React.FC = () => {
  const { t } = useLocalisation();
  const [onboarded, setOnboarded] = useState(false);
  const [screen, setScreen] = useState<"feed" | "ask" | "profile">("feed");

  // Default seeded pilot farm #1 (Limpopo smallholder) — switched via Auth / Profile Switcher
  const farmId = 1;
  const userId = 1;

  if (!onboarded) {
    return <OnboardingScreen onComplete={() => setOnboarded(true)} />;
  }

  return (
    <SafeAreaView style={styles.root}>
      <View style={styles.content}>
        {screen === "feed" ? <HomeFeedScreen farmId={farmId} userId={userId} /> : null}
        {screen === "ask" ? <AskSwiluvaScreen farmId={farmId} userId={userId} /> : null}
        {screen === "profile" ? <FarmProfileScreen farmId={farmId} /> : null}
      </View>

      {/* Unified assistant navigation — NO Agri vs Hazard module tabs */}
      <View style={styles.navBar}>
        <TouchableOpacity style={styles.navBtn} onPress={() => setScreen("feed")}>
          <Text style={[styles.navText, screen === "feed" && styles.navActive]}>{`🌾 ${t("nav.home_feed")}`}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navBtn} onPress={() => setScreen("ask")}>
          <Text style={[styles.navText, screen === "ask" && styles.navActive]}>{`🎙️ ${t("nav.ask_swiluva")}`}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navBtn} onPress={() => setScreen("profile")}>
          <Text style={[styles.navText, screen === "profile" && styles.navActive]}>{`👤 ${t("nav.profile")}`}</Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
};

export default function App() {
  return (
    <LocalisationProvider>
      <MainShell />
    </LocalisationProvider>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#F5F7F5" },
  content: { flex: 1 },
  navBar: { flexDirection: "row", backgroundColor: "#FFF", borderTopWidth: 1, borderTopColor: "#DDD" },
  navBtn: { flex: 1, minHeight: 56, alignItems: "center", justifyContent: "center", paddingHorizontal: 4 },
  navText: { fontSize: 12, color: "#555", fontWeight: "600", textAlign: "center" },
  navActive: { color: "#1B5E20", fontWeight: "800" },
});
