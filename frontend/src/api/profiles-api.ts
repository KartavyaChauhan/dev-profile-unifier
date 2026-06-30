import type {
  CanonicalProfile,
  JobStatus,
  ProfileDetail,
  ProfilesListResponse,
  ProvidersResponse,
  ResolveProfileRequest,
  ResolveProfileResponse,
} from "../types/api";
import { http } from "./http";

export async function resolveProfile(
  payload: ResolveProfileRequest,
  options?: { signal?: AbortSignal },
) {
  const { data } = await http.post<ResolveProfileResponse>("/profiles/resolve", payload, {
    signal: options?.signal,
  });
  return data;
}

export async function listProfiles(params: {
  page: number;
  size: number;
  provider?: string;
  search?: string;
  sort_by?: string;
  sort_order?: "asc" | "desc";
}) {
  const { data } = await http.get<ProfilesListResponse>("/profiles", { params });
  return data;
}

export async function getProfile(profileId: string) {
  const { data } = await http.get<ProfileDetail>(`/profiles/${profileId}`);
  return data;
}

export async function getCanonicalProfile(canonicalId: string) {
  const { data } = await http.get<CanonicalProfile>(`/canonical/${canonicalId}`);
  return data;
}

export async function listProviders() {
  const { data } = await http.get<ProvidersResponse>("/providers");
  return data;
}

export async function getJob(jobId: string) {
  const { data } = await http.get<JobStatus>(`/jobs/${jobId}`);
  return data;
}
