import React, { useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { FeedCard, FeedItemDTO } from "../components/FeedCard";
import { useLocalisation } from "../i18n/LocalisationContext";
import { apiFetch, fetchWithOfflineCache } from "../services/api";

export const HomeFeedScreen: React.FC<{ farmId: number; userId: number }> = ({ farmId, userId }) => {
  const { language, t } = useLocalisation();
  const [items, setItems] = useState<FeedItemDTO[]>([]);
  const [offline, setOffline] = useState(false);

  const loadFeed = async () => {
    const res = await fetchWithOfflineCache<{ items: FeedItemDTO[] }>(
      `swiluva_feed_${farmId}_${language}`,
      `/api/feed/${farmId}?lang=${language}`
    );
    if (res.data?.items) setItems(res.data.items.slice(0, 7));
    setOffline(res.offline);
  };

  useEffect(() => {
    loadFeed();
  }, [farmId, language]);

  const markDone = async (id: number) => {
    setItems((prev) => prev.filter((it) => it.id !== id));
    try {
      await apiFetch(`/api/feed/items/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "done", user_id: userId }),
      });
    } catch {
      // Optimistic offline completion
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.title}>{t("nav.home_feed")}</Text>
      {offline ? (
        <View style={styles.offlineBanner}>
          <Text style={styles.offlineText}>{t("feed.offline_banner")}</Text>
        </View>
      ) : null}
      {items.map((item) => (
        <FeedCard key={item.id} item={item} onDone={markDone} />
      ))}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { padding: 14, backgroundColor: "#F5F7F5", flexGrow: 1 },
  title: { fontSize: 22, fontWeight: "800", color: "#1B5E20", marginBottom: 12 },
  offlineBanner: { backgroundColor: "#FFF3CD", padding: 10, borderRadius: 8, marginBottom: 12 },
  offlineText: { color: "#664D03", fontSize: 13 },
});
