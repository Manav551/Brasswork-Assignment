export type RuleResultType = "pass" | "fail" | "unclear";
export type DecisionType = "book_induction" | "ask_more_info" | "decline";

export interface DecisionSummary {
  id: number;
  application_id: string;
  decision: DecisionType;
  reason: string;
  staff_note: string;
  created_at: string;
}

export interface RuleCheckItem {
  application_id: string;
  area_id: string;
  check: string;
  result: RuleResultType;
  detail: string;
}

export interface SuggestedArea {
  area_id: string;
  reason: string;
}

export interface EvidenceQuote {
  field: string;
  quote: string;
}

export interface ApplicationDraft {
  application_id: string;
  tags: string[];
  summary: string;
  suggested_areas: SuggestedArea[];
  evidence: EvidenceQuote[];
  questions_for_staff: string[];
  needs_review: boolean;
  review_reasons: string[];
  drafted_by: "llm" | "offline";
  model: string;
}

export interface ApplicationListItem {
  application_id: string;
  applicant_name: string;
  email: string;
  phone: string;
  submitted_at: string;
  channel: string;
  requested_areas: string[];
  overall_rule_status: RuleResultType;
  rule_summary: Record<string, number>;
  needs_review: boolean;
  tags: string[];
  latest_decision: DecisionSummary | null;
}

export interface PaginatedApplicationsResponse {
  items: ApplicationListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApplicationDetailResponse {
  application: Record<string, any>;
  rule_checks: RuleCheckItem[];
  draft: ApplicationDraft | null;
  latest_decision: DecisionSummary | null;
  decision_history: DecisionSummary[];
}

export interface AreaCount {
  area_id: string;
  name: string;
  status: string;
  capacity: number;
  application_count: number;
  pass_count: number;
  fail_count: number;
  unclear_count: number;
}

export interface OverviewAnalyticsResponse {
  total_lines: number;
  valid_applications: number;
  current_applications: number;
  rejected_count: number;
  superseded_count: number;
  needs_review_count: number;
  decisions_recorded_count: number;
  awaiting_decision_count: number;
  applications_by_area: AreaCount[];
  applications_by_channel: { channel: string; count: number }[];
  rule_result_distribution: { result: string; count: number }[];
  tag_distribution: { tag: string; count: number }[];
  decision_distribution: { decision: string; count: number }[];
  recent_applications: ApplicationListItem[];
  recent_decisions: {
    id: number;
    application_id: string;
    applicant_name: string;
    decision: DecisionType;
    reason: string;
    staff_note: string;
    created_at: string;
  }[];
  rejected_records: { line_number: string; application_id: string; reason: string }[];
  superseded_records: { application_id: string; replaced_by: string }[];
}

export interface PipelineStatusResponse {
  status: string;
  offline_mode: boolean;
  llm_configured: boolean;
  llm_model: string;
  llm_base_url: string;
  total_lines: number;
  current_applications: number;
  rejected_count: number;
  superseded_count: number;
  rule_check_rows: number;
  drafts_count: number;
  last_run_at: string | null;
  areas: {
    area_id: string;
    name: string;
    min_age: number;
    guardian_below: number;
    induction: string;
    open_slots: [string, string, string][];
    capacity: number;
    status: string;
    note?: string | null;
  }[];
}
