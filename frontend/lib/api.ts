import type {
  ApplicationDetailResponse,
  ApplicationDraft,
  DecisionSummary,
  DecisionType,
  OverviewAnalyticsResponse,
  PaginatedApplicationsResponse,
  PipelineStatusResponse,
  RuleCheckItem,
} from "@/types/brasswork";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) message = String(body.detail);
    } catch {
      // ignore JSON parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export interface ApplicationQueryParams {
  search?: string;
  area?: string;
  rule_result?: string;
  needs_review?: string;
  decision?: string;
  tag?: string;
  sort?: string;
  page?: number;
  page_size?: number;
}

export function fetchApplications(
  params: ApplicationQueryParams = {}
): Promise<PaginatedApplicationsResponse> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== "") {
      qs.set(key, String(val));
    }
  });
  return apiFetch<PaginatedApplicationsResponse>(`/api/applications?${qs.toString()}`);
}

export function fetchApplicationDetail(id: string): Promise<ApplicationDetailResponse> {
  return apiFetch<ApplicationDetailResponse>(`/api/applications/${encodeURIComponent(id)}`);
}

export function fetchApplicationRules(id: string): Promise<RuleCheckItem[]> {
  return apiFetch<RuleCheckItem[]>(`/api/applications/${encodeURIComponent(id)}/rules`);
}

export function fetchApplicationDraft(id: string): Promise<ApplicationDraft> {
  return apiFetch<ApplicationDraft>(`/api/applications/${encodeURIComponent(id)}/draft`);
}

export function fetchRuleChecksExplorer(params: {
  area?: string;
  check?: string;
  result?: string;
  search?: string;
}): Promise<{ items: (RuleCheckItem & { applicant_name: string })[]; total: number }> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) qs.set(k, v);
  });
  return apiFetch(`/api/applications/rules/explorer?${qs.toString()}`);
}

export function fetchOverviewAnalytics(): Promise<OverviewAnalyticsResponse> {
  return apiFetch<OverviewAnalyticsResponse>("/api/analytics/overview");
}

export function fetchPipelineStatus(): Promise<PipelineStatusResponse> {
  return apiFetch<PipelineStatusResponse>("/api/pipeline/status");
}

export function runPipelineApi(offline: boolean): Promise<PipelineStatusResponse> {
  return apiFetch<PipelineStatusResponse>("/api/pipeline/run", {
    method: "POST",
    body: JSON.stringify({ offline }),
  });
}

export function fetchDecisions(): Promise<{
  items: (DecisionSummary & { applicant_name: string; requested_areas: string[] })[];
  total: number;
}> {
  return apiFetch("/api/decisions");
}

export function submitDecision(payload: {
  application_id: string;
  decision: DecisionType;
  reason: string;
  staff_note: string;
}): Promise<DecisionSummary> {
  return apiFetch<DecisionSummary>("/api/decisions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getDecisionsExportUrl(): string {
  return `${API_BASE_URL}/api/decisions/export`;
}
