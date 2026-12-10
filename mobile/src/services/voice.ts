import * as Speech from "expo-speech";
import { Audio } from "expo-av";
import { API_BASE_URL } from "./api";

const TTS_LOCALE_MAP: Record<string, string> = {
  en: "en-ZA",
  sw: "sw-KE",
  fr: "fr-FR",
  pt: "pt-PT",
  zu: "zu-ZA",
  st: "st-ZA",
};

/**
 * Low-literacy voice playback:
 * - Uses on-device TTS for en, sw, fr, pt, zu, st
 * - Uses pre-recorded audio fallback for Xitsonga (ts)
 */
export async function playVoice(text: string, languageCode: string, audioUrl?: string | null) {
  if (languageCode === "ts" && audioUrl) {
    try {
      const fullUrl = audioUrl.startsWith("http") ? audioUrl : `${API_BASE_URL}${audioUrl}`;
      const { sound } = await Audio.Sound.createAsync({ uri: fullUrl });
      await sound.playAsync();
      return;
    } catch {
      // Fallback to Speech if offline audio unavailable
    }
  }
  Speech.stop();
  Speech.speak(text, {
    language: TTS_LOCALE_MAP[languageCode] || "en-ZA",
    rate: 0.92,
  });
}
