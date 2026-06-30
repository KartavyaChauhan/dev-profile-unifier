import { useMemo } from "react";

import type { ResolveHistoryItem } from "../types/api";

const STORAGE_KEY = "dev-profile-unifier:resolve-history";

export function pushResolveHistory(item: ResolveHistoryItem) {
  const current = getResolveHistory();
  const next = [item, ...current].slice(0, 50);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
}

export function getResolveHistory() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return [] as ResolveHistoryItem[];
  try {
    return JSON.parse(raw) as ResolveHistoryItem[];
  } catch {
    return [] as ResolveHistoryItem[];
  }
}

export function useResolveHistory() {
  return useMemo(() => getResolveHistory(), []);
}
