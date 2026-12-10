import React, { createContext, useContext, useEffect, useState } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { apiFetch } from "../services/api";

export interface LanguageOption {
  code: string;
  name: string;
  native_name: string;
  tts_available: boolean;
  active: boolean;
}

interface LocalisationState {
  language: string;
  languages: LanguageOption[];
  setLanguage: (code: string) => Promise<void>;
  t: (stringId: string) => string;
}

const DEFAULT_LANGUAGES: LanguageOption[] = [
  { code: "en", name: "English", native_name: "English", tts_available: true, active: true },
  { code: "sw", name: "Swahili", native_name: "Kiswahili", tts_available: true, active: true },
  { code: "fr", name: "French", native_name: "Français", tts_available: true, active: true },
  { code: "pt", name: "Portuguese", native_name: "Português", tts_available: true, active: true },
  { code: "ts", name: "Xitsonga", native_name: "Xitsonga", tts_available: false, active: true },
  { code: "zu", name: "isiZulu", native_name: "isiZulu", tts_available: true, active: true },
  { code: "st", name: "Sesotho", native_name: "Sesotho", tts_available: true, active: true },
];

const LocalisationContext = createContext<LocalisationState>({
  language: "en",
  languages: DEFAULT_LANGUAGES,
  setLanguage: async () => {},
  t: (id) => id,
});

export const LocalisationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguageState] = useState<string>("en");
  const [languages, setLanguages] = useState<LanguageOption[]>(DEFAULT_LANGUAGES);
  const [bundle, setBundle] = useState<Record<string, string>>({});

  const loadBundle = async (code: string) => {
    const cacheKey = `swiluva_i18n_${code}`;
    try {
      const cached = await AsyncStorage.getItem(cacheKey);
      if (cached) setBundle(JSON.parse(cached));
    } catch {}
    try {
      const res = await apiFetch(`/api/localisation/bundle/${code}`);
      if (res?.strings) {
        setBundle(res.strings);
        await AsyncStorage.setItem(cacheKey, JSON.stringify(res.strings));
      }
    } catch {
      // Offline: keep cached bundle
    }
  };

  useEffect(() => {
    (async () => {
      const savedLang = (await AsyncStorage.getItem("swiluva_lang")) || "en";
      setLanguageState(savedLang);
      await loadBundle(savedLang);
      try {
        const res = await apiFetch("/api/localisation/languages");
        if (res?.languages?.length) setLanguages(res.languages);
      } catch {}
    })();
  }, []);

  const setLanguage = async (code: string) => {
    setLanguageState(code);
    await AsyncStorage.setItem("swiluva_lang", code);
    await loadBundle(code);
  };

  const t = (stringId: string): string => bundle[stringId] || stringId;

  return (
    <LocalisationContext.Provider value={{ language, languages, setLanguage, t }}>
      {children}
    </LocalisationContext.Provider>
  );
};

export const useLocalisation = () => useContext(LocalisationContext);
