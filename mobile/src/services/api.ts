import AsyncStorage from "@react-native-async-storage/async-storage";

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000";

export async function apiFetch(path: string, options: RequestInit = {}) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return res.json();
}

export async function fetchWithOfflineCache<T>(cacheKey: string, path: string): Promise<{ data: T | null; offline: boolean }> {
  try {
    const data = await apiFetch(path);
    await AsyncStorage.setItem(cacheKey, JSON.stringify(data));
    return { data, offline: false };
  } catch {
    const cached = await AsyncStorage.getItem(cacheKey);
    return { data: cached ? JSON.parse(cached) : null, offline: true };
  }
}

export async function queueOfflinePhotoScan(payload: { farmId: number; plotId: number; uri: string; lang: string }) {
  const key = "swiluva_queued_scans";
  const raw = await AsyncStorage.getItem(key);
  const list = raw ? JSON.parse(raw) : [];
  list.push({ ...payload, queuedAt: new Date().toISOString() });
  await AsyncStorage.setItem(key, JSON.stringify(list));
}
