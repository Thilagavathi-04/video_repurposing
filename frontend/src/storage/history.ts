import type { ChatHistoryEntry } from "../types/pipeline";

const STORAGE_KEY = "video_repurposing_chat_history_v1";
const MAX_HISTORY_ITEMS = 50;

export function loadHistory(): ChatHistoryEntry[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveHistory(entries: ChatHistoryEntry[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(entries.slice(0, MAX_HISTORY_ITEMS)));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function upsertHistoryEntry(
  entries: ChatHistoryEntry[],
  entry: ChatHistoryEntry
): ChatHistoryEntry[] {
  const filtered = entries.filter((e) => e.id !== entry.id);
  const next = [entry, ...filtered].slice(0, MAX_HISTORY_ITEMS);
  saveHistory(next);
  return next;
}

export function removeHistoryEntry(entries: ChatHistoryEntry[], id: string): ChatHistoryEntry[] {
  const next = entries.filter((e) => e.id !== id);
  saveHistory(next);
  return next;
}

export function clearHistoryStorage(): ChatHistoryEntry[] {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore
  }
  return [];
}
