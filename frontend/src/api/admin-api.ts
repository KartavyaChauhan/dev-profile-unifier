import type {
  AdminError,
  EntityResolutionRun,
  IngestionRun,
  LLMSummary,
  PaginatedResponse,
  PipelineRun,
} from "../types/api";
import { http } from "./http";

export async function listIngestionRuns(params: {
  page: number;
  size: number;
  status?: string;
}) {
  const { data } = await http.get<PaginatedResponse<IngestionRun>>("/admin/ingestions", {
    params,
  });
  return data;
}

export async function listEntityResolutionRuns(params: {
  page: number;
  size: number;
  status?: string;
}) {
  const { data } = await http.get<PaginatedResponse<EntityResolutionRun>>(
    "/admin/entity-resolution",
    { params },
  );
  return data;
}

export async function listLlmSummaries(params: {
  page: number;
  size: number;
  model_name?: string;
}) {
  const { data } = await http.get<PaginatedResponse<LLMSummary>>(
    "/admin/llm-summaries",
    { params },
  );
  return data;
}

export async function listPipelineRuns(params: { page: number; size: number }) {
  const { data } = await http.get<PaginatedResponse<PipelineRun>>("/admin/pipeline-runs", {
    params,
  });
  return data;
}

export async function listAdminErrors(params: { page: number; size: number }) {
  const { data } = await http.get<PaginatedResponse<AdminError>>("/admin/errors", {
    params,
  });
  return data;
}
