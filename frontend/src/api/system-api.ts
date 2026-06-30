import type { HealthResponse, MetricsResponse } from "../types/api";
import { http } from "./http";

export async function getHealth() {
  const { data } = await http.get<HealthResponse>("/health");
  return data;
}

export async function getMetrics() {
  const { data } = await http.get<MetricsResponse>("/metrics");
  return data;
}
