import axios from "axios";

import type { ApiErrorResponse } from "../types/api";

export class ApiError extends Error {
  status?: number;
  code?: string;
  requestId?: string | null;
  details?: Record<string, unknown>;

  constructor(message: string, options?: Partial<ApiError>) {
    super(message);
    this.name = "ApiError";
    Object.assign(this, options);
  }
}

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const http = axios.create({
  baseURL: apiBaseUrl,
  timeout: 60_000,
});

http.interceptors.request.use((config) => {
  const requestId =
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : Math.random().toString(36).slice(2);
  config.headers.set("X-Request-ID", requestId);
  return config;
});

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const data = error.response?.data as ApiErrorResponse | undefined;
    const apiError = new ApiError(
      data?.error?.message || error.message || "Unexpected API error",
      {
        status: error.response?.status,
        code: data?.error?.code,
        requestId: data?.error?.request_id,
        details: data?.error?.details,
      },
    );
    return Promise.reject(apiError);
  },
);
