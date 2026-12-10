import React from "react";
import { Modal, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { useLocalisation } from "../i18n/LocalisationContext";

export const ConsentModal: React.FC<{
  visible: boolean;
  onDecision: (granted: boolean) => void;
}> = ({ visible, onDecision }) => {
  const { t } = useLocalisation();
  return (
    <Modal visible={visible} transparent animationType="fade">
      <View style={styles.overlay}>
        <View style={styles.box}>
          <Text style={styles.title}>{t("consent.gemini_title")}</Text>
          <Text style={styles.body}>{t("consent.gemini_body")}</Text>
          <TouchableOpacity style={[styles.btn, styles.accept]} onPress={() => onDecision(true)}>
            <Text style={styles.acceptText}>{t("consent.accept")}</Text>
          </TouchableOpacity>
          <TouchableOpacity style={[styles.btn, styles.decline]} onPress={() => onDecision(false)}>
            <Text style={styles.declineText}>{t("consent.decline")}</Text>
          </TouchableOpacity>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: "rgba(0,0,0,0.55)", justifyContent: "center", padding: 20 },
  box: { backgroundColor: "#FFF", borderRadius: 14, padding: 20 },
  title: { fontSize: 18, fontWeight: "700", marginBottom: 10, color: "#1B1B1B" },
  body: { fontSize: 14, lineHeight: 20, color: "#333", marginBottom: 16 },
  btn: { minHeight: 48, borderRadius: 10, alignItems: "center", justifyContent: "center", marginBottom: 10 },
  accept: { backgroundColor: "#1B5E20" },
  acceptText: { color: "#FFF", fontWeight: "700", fontSize: 15 },
  decline: { backgroundColor: "#E0E0E0" },
  declineText: { color: "#1B1B1B", fontWeight: "600", fontSize: 15 },
});
