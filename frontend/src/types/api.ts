export type PageMeta = {
  page: number;
  size: number;
  total: number;
  total_pages: number;
};

export type ApiErrorResponse = {
  error: {
    code: string;
    message: string;
    request_id?: string | null;
    details?: Record<string, unknown>;
  };
};

export type PipelineErrorInfo = {
  provider?: string | null;
  stage?: string | null;
  type: string;
  retryable: boolean;
  reason: string;
};

export type PipelineResult = {
  request_id: string;
  duration_ms: number;
  providers_attempted: string[];
  providers_succeeded: string[];
  providers_failed: string[];
  entity_resolution_run_id?: string | null;
  canonical_person_id?: string | null;
  gemini_invoked: boolean;
  final_confidence: number;
  final_decision: string;
  summary_generated: boolean;
  errors: PipelineErrorInfo[];
};

export type ResolveProfileRequest = {
  identifier: string;
};

export type ResolveProfileResponse = {
  result: PipelineResult;
};

export type Profile = {
  id: string;
  provider: string;
  external_id: string;
  username?: string | null;
  display_name?: string | null;
  profile_url?: string | null;
  location?: string | null;
  website_url?: string | null;
  last_seen_at: string;
  canonical_person_id?: string | null;
};

export type ProfileDetail = Profile & {
  bio?: string | null;
  avatar_url?: string | null;
  normalized_payload: Record<string, unknown>;
};

export type ProfilesListResponse = {
  items: Profile[];
  page: PageMeta;
};

export type CanonicalProfile = {
  id: string;
  display_name?: string | null;
  username?: string | null;
  bio?: string | null;
  location?: string | null;
  website_url?: string | null;
  avatar_url?: string | null;
  status: string;
  linked_profiles: number;
  versions: number;
  llm_summaries: number;
};

export type Provider = {
  name: string;
  slug: string;
  base_url?: string | null;
};

export type ProvidersResponse = {
  items: Provider[];
};

export type JobStatus = {
  id: string;
  job_type: string;
  job_id: string;
  status: string;
  started_at?: string | null;
  finished_at?: string | null;
  duration_ms?: number | null;
  error_message?: string | null;
  metadata: Record<string, unknown>;
};

export type IngestionRun = {
  id: string;
  request_id?: string | null;
  status: string;
  trigger_type: string;
  started_at?: string | null;
  finished_at?: string | null;
  error_message?: string | null;
  run_metadata: Record<string, unknown>;
};

export type EntityResolutionRun = {
  id: string;
  ingestion_run_id?: string | null;
  status: string;
  resolver_version: string;
  started_at?: string | null;
  finished_at?: string | null;
  parameters: Record<string, unknown>;
  notes?: string | null;
};

export type LLMSummary = {
  id: string;
  canonical_person_id: string;
  entity_resolution_run_id?: string | null;
  summary_text: string;
  model_provider: string;
  model_name: string;
  prompt_version: string;
  created_at: string;
};

export type PipelineRun = {
  request_id: string;
  ingestion_run_count: number;
  latest_status: string;
  latest_started_at?: string | null;
  latest_finished_at?: string | null;
};

export type AdminError = {
  source: string;
  id: string;
  status: string;
  error_message: string;
  created_at?: string | null;
};

export type PaginatedResponse<T> = {
  items: T[];
  page: PageMeta;
};

export type MetricsResponse = {
  timestamp: string;
  app: string;
  metrics: {
    requests_total: number;
    requests_error_total: number;
    requests_avg_duration_ms: number;
    routes: Record<
      string,
      {
        count: number;
        error_count: number;
        avg_duration_ms: number;
      }
    >;
  };
};

export type HealthResponse = {
  status: string;
};

export type ResolveHistoryItem = {
  request_id: string;
  final_confidence: number;
  final_decision: string;
  created_at: string;
};
