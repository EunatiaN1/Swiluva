import React from "react";
import { Linking, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { useLocalisation } from "../i18n/LocalisationContext";
import { playVoice } from "../services/voice";

export interface FeedItemDTO {
  id: number;
  item_type: "action" | "alert" | "advice" | "insight";
  item_type_label: string;
  priority_rank: number;
  text: string;
  reason: string;
  due_date: string | null;
  source_tool: string;
  via_tool_label: string;
  whatsapp_card: string;
  disclaimer: string | null;
  audio_url: string | null;
}

const ICONS: Record<string, string> = {
  action: "🌱",
  alert: "⚠️",
  advice: "🧪",
  insight: "🔎",
};

const BORDER_COLORS: Record<string, string> = {
  action: "#2E7D32",
  alert: "#C62828",
  advice: "#1565C0",
  insight: "#EF6C00",
};

export const FeedCard: React.FC<{
  item: FeedItemDTO;
  onDone: (id: number) => void;
}> = ({ item, onDone }) => {
  const { language, t } = useLocalisation();

  const shareWhatsApp = () => {
    const url = `whatsapp://send?text=${encodeURIComponent(item.whatsapp_card)}`;
    Linking.openURL(url).catch(() => {});
  };

  return (
    <View style={[styles.card, { borderLeftColor: BORDER_COLORS[item.item_type] || "#2E7D32" }]}>
      <View style={styles.headerRow}>
        <Text style={styles.badge}>
          {`${ICONS[item.item_type] || "🌱"} ${item.item_type_label}`}
        </Text>
        <Text style={styles.via}>{item.via_tool_label}</Text>
      </View>

      <Text style={styles.body}>{item.text}</Text>
      <Text style={styles.reason}>{item.reason}</Text>
      {item.due_date ? <Text style={styles.due}>{item.due_date}</Text> : null}
      {item.disclaimer ? <Text style={styles.disclaimer}>{item.disclaimer}</Text> : null}

      <View style={styles.actionsRow}>
        <TouchableOpacity
          style={[styles.btn, styles.doneBtn]}
          onPress={() => onDone(item.id)}
          accessibilityRole="button"
        >
          <Text style={styles.doneText}>{t("feed.done")}</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.btn}
          onPress={() => playVoice(item.text, language, item.audio_url)}
          accessibilityRole="button"
        >
          <Text style={styles.btnText}>{`🔊 ${t("feed.listen")}`}</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.btn} onPress={shareWhatsApp} accessibilityRole="button">
          <Text style={styles.btnText}>{`↗ ${t("feed.share_whatsapp")}`}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 12,
    padding: 14,
    marginBottom: 12,
    borderLeftWidth: 5,
    elevation: 2,
  },
  headerRow: { flexDirection: "row", justifyContent: "space-between", marginBottom: 6 },
  badge: { fontWeight: "700", fontSize: 13, color: "#1B1B1B" },
  via: { fontSize: 11, color: "#5F6368" },
  body: { fontSize: 16, lineHeight: 22, color: "#111111", marginBottom: 6 },
  reason: { fontSize: 13, color: "#444444", marginBottom: 4 },
  due: { fontSize: 12, color: "#666666", marginBottom: 6 },
  disclaimer: { fontSize: 11, color: "#8B0000", fontStyle: "italic", marginBottom: 8 },
  actionsRow: { flexDirection: "row", gap: 8, marginTop: 4 },
  btn: {
    minHeight: 48,
    flex: 1,
    borderRadius: 8,
    backgroundColor: "#EEF2F6",
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 8,
  },
  doneBtn: { backgroundColor: "#1B5E20" },
  doneText: { color: "#FFFFFF", fontWeight: "700", fontSize: 14 },
  btnText: { color: "#1B1B1B", fontWeight: "600", fontSize: 13 },
});
