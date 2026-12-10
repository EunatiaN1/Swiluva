import React, { useEffect, useState } from "react";
import { Linking, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ConsentModal } from "../components/ConsentModal";
import { useLocalisation } from "../i18n/LocalisationContext";
import { apiFetch } from "../services/api";
import { playVoice } from "../services/voice";

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  text: string;
  viaTool?: string;
  disclaimer?: string | null;
  whatsappCard?: string;
  audioUrl?: string | null;
}

export const AskSwiluvaScreen: React.FC<{ farmId: number; userId: number }> = ({ farmId, userId }) => {
  const { language, t } = useLocalisation();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatTurn[]>([]);
  const [showConsent, setShowConsent] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const c = await apiFetch(`/api/conversation/consent/${userId}`);
        if (c && c.has_decided === false) setShowConsent(true);
      } catch {}
    })();
  }, [userId]);

  const submitConsent = async (granted: boolean) => {
    setShowConsent(false);
    try {
      await apiFetch("/api/conversation/consent", {
        method: "POST",
        body: JSON.stringify({ user_id: userId, granted }),
      });
    } catch {}
  };

  const sendMessage = async (textToSend?: string) => {
    const msg = (textToSend ?? input).trim();
    if (!msg) return;
    setInput("");
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: "user", text: msg }]);

    try {
      const res = await apiFetch("/api/conversation/ask", {
        method: "POST",
        body: JSON.stringify({
          user_id: userId,
          farm_id: farmId,
          message: msg,
          language_code: language,
          use_gemini: true,
        }),
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${res.message_id || Date.now()}`,
          role: "assistant",
          text: res.text,
          viaTool: res.via_tool_label,
          disclaimer: res.disclaimer,
          whatsappCard: res.whatsapp_card,
          audioUrl: res.audio_url,
        },
      ]);
    } catch {
      // Offline templated fallback — never a blank error screen
      setMessages((prev) => [
        ...prev,
        {
          id: `off-${Date.now()}`,
          role: "assistant",
          text: t("feed.offline_banner"),
        },
      ]);
    }
  };

  return (
    <View style={styles.container}>
      <ConsentModal visible={showConsent} onDecision={submitConsent} />
      <Text style={styles.title}>{t("nav.ask_swiluva")}</Text>

      <View style={styles.quickRow}>
        <TouchableOpacity style={styles.quickBtn} onPress={() => sendMessage("My tomato leaves have brown spots")}>
          <Text style={styles.quickText}>{`📷 ${t("chat.photo_button")}`}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickBtn} onPress={() => sendMessage("Is my soil good for maize?")}>
          <Text style={styles.quickText}>{`🧪 ${t("chat.soil_button")}`}</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.quickBtn} onPress={() => sendMessage("Will it flood here this week?")}>
          <Text style={styles.quickText}>{`🗺️ ${t("chat.risk_button")}`}</Text>
        </TouchableOpacity>
      </View>

      <ScrollView style={styles.log}>
        {messages.map((m) => (
          <View key={m.id} style={[styles.bubble, m.role === "user" ? styles.userBubble : styles.botBubble]}>
            {m.viaTool ? <Text style={styles.via}>{m.viaTool}</Text> : null}
            <Text style={styles.msgText}>{m.text}</Text>
            {m.disclaimer ? <Text style={styles.disclaimer}>{m.disclaimer}</Text> : null}
            {m.role === "assistant" ? (
              <View style={styles.msgActions}>
                <TouchableOpacity onPress={() => playVoice(m.text, language, m.audioUrl)}>
                  <Text style={styles.actionLink}>{`🔊 ${t("feed.listen")}`}</Text>
                </TouchableOpacity>
                {m.whatsappCard ? (
                  <TouchableOpacity
                    onPress={() => Linking.openURL(`whatsapp://send?text=${encodeURIComponent(m.whatsappCard!)}`).catch(() => {})}
                  >
                    <Text style={styles.actionLink}>{`↗ ${t("feed.share_whatsapp")}`}</Text>
                  </TouchableOpacity>
                ) : null}
              </View>
            ) : null}
          </View>
        ))}
      </ScrollView>

      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          value={input}
          onChangeText={setInput}
          placeholder={t("chat.placeholder")}
        />
        <TouchableOpacity style={styles.sendBtn} onPress={() => sendMessage()}>
          <Text style={styles.sendText}>{t("chat.send")}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, padding: 14, backgroundColor: "#F5F7F5" },
  title: { fontSize: 22, fontWeight: "800", color: "#1B5E20", marginBottom: 10 },
  quickRow: { flexDirection: "row", gap: 6, marginBottom: 10 },
  quickBtn: { flex: 1, minHeight: 48, backgroundColor: "#E8F5E9", borderRadius: 8, alignItems: "center", justifyContent: "center", padding: 6 },
  quickText: { fontSize: 12, fontWeight: "700", color: "#1B5E20" },
  log: { flex: 1, marginBottom: 8 },
  bubble: { borderRadius: 12, padding: 12, marginBottom: 8, maxWidth: "92%" },
  userBubble: { alignSelf: "flex-end", backgroundColor: "#DCF8C6" },
  botBubble: { alignSelf: "flex-start", backgroundColor: "#FFFFFF", elevation: 1 },
  via: { fontSize: 11, fontWeight: "700", color: "#1565C0", marginBottom: 4 },
  msgText: { fontSize: 15, lineHeight: 21, color: "#111" },
  disclaimer: { fontSize: 11, color: "#8B0000", marginTop: 6, fontStyle: "italic" },
  msgActions: { flexDirection: "row", gap: 16, marginTop: 8 },
  actionLink: { fontSize: 13, fontWeight: "700", color: "#1B5E20" },
  inputRow: { flexDirection: "row", gap: 8 },
  input: { flex: 1, minHeight: 48, backgroundColor: "#FFF", borderRadius: 10, paddingHorizontal: 12, borderWidth: 1, borderColor: "#CCC" },
  sendBtn: { minHeight: 48, paddingHorizontal: 16, backgroundColor: "#1B5E20", borderRadius: 10, alignItems: "center", justifyContent: "center" },
  sendText: { color: "#FFF", fontWeight: "700" },
});
