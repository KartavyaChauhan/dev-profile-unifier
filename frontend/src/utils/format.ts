import { formatDistanceToNowStrict, parseISO } from "date-fns";

export function formatTimestamp(value?: string | null) {
  if (!value) return "-";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

export function formatRelative(value?: string | null) {
  if (!value) return "-";
  try {
    return formatDistanceToNowStrict(parseISO(value), { addSuffix: true });
  } catch {
    return value;
  }
}

export function formatDurationMs(value?: number | null) {
  if (typeof value !== "number") return "-";
  if (value < 1000) return `${Math.round(value)} ms`;
  return `${(value / 1000).toFixed(2)} s`;
}

export function percent(value: number, digits = 1) {
  return `${value.toFixed(digits)}%`;
}
