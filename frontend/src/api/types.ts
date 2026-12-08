export type EvidenceStatus =
  | "supported"
  | "claimed"
  | "missing"
  | "conflict"
  | "not_applicable"
  | "needs_confirmation";

export type ProjectFieldKey =
  | "summary"
  | "motivation"
  | "target_users"
  | "user_problem"
  | "goal_metrics"
  | "personal_scope"
  | "actions_decisions"
  | "alternatives"
  | "results_evidence"
  | "reflection"
  | "missing_evidence"
  | "role_mapping";

export interface User {
  id: string;
  email: string;
  phone?: string | null;
}

export interface Profile {
  id?: string;
  target_role?: string | null;
  role_family?:
    | "product"
    | "operations"
    | "new_media"
    | "marketing"
    | "sales_business"
    | "customer_success"
    | "human_resources"
    | "finance_legal"
    | "supply_chain"
    | "design"
    | "data_analysis"
    | "general"
    | "other"
    | null;
  identity?: "student" | "graduate" | "social" | "transition" | null;
  job_type?: "campus" | "social" | "internship" | "any" | null;
  experience_band?: "0" | "1_3" | "3_5" | "5_plus" | null;
  cities?: string[];
  major?: string | null;
  age_optional?: number | null;
  target_industries?: string[];
  version?: number;
  updated_at?: string;
  is_complete?: boolean;
}

export interface MeResponse {
  user: User;
  profile: Profile | null;
  needs_onboarding?: boolean;
}

export interface ResumeDetail {
  id: string;
  title: string;
  source_type: "paste" | "upload" | string;
  status: "needs_confirmation" | "confirmed" | string;
  parsed: {
    basic?: Record<string, unknown>;
    education?: Array<Record<string, unknown>>;
    work_experiences?: Array<Record<string, unknown>>;
    projects?: Array<Record<string, unknown>>;
    skills?: Array<Record<string, unknown>>;
  };
  uncertainties?: Array<{ field?: string; reason?: string }>;
  confirmed_at?: string | null;
  version: number;
  created_at?: string;
}

export interface ResumeList {
  items: ResumeDetail[];
  next_cursor?: string | null;
}

export interface ApiErrorBody {
  error?: {
    code?: string;
    message?: string;
    retryable?: boolean;
    details?: Record<string, unknown>;
    trace_id?: string;
  };
  detail?: string;
}

export interface SourceRef {
  id: string;
  kind?: string;
  label?: string;
  excerpt?: string;
  available?: boolean;
}

export interface Requirement {
  id?: string;
  kind?: string;
  requirement_text?: string;
  text?: string;
  source_ref?: string;
  source_span?: string;
  competency?: string | null;
  status?: MatchStatus;
  explanation?: string | null;
  evidence_refs?: SourceRef[];
}

export type MatchStatus =
  | "evidence_matched"
  | "claimed"
  | "transferable"
  | "not_mentioned"
  | "not_matched"
  | "not_applicable";

export interface JobStructured {
  job_title?: string | null;
  job_type?: string;
  responsibilities?: Requirement[];
  hard_requirements?: Requirement[];
  preferred_requirements?: Requirement[];
  capability_signals?: Requirement[];
  requirements?: Requirement[];
  risks?: Array<{ message?: string; severity?: string } | string>;
  warnings?: string[];
  uncertainties?: string[];
}

export interface JobRevision {
  id: string;
  raw_jd: string;
  structured?: JobStructured;
  structured_json?: JobStructured;
  revision_no?: number;
}

export interface JobDetail {
  id: string;
  title: string;
  company: string | null;
  source_type?: string;
  source_url?: string | null;
  status: string;
  priority: "high" | "medium" | "low";
  match_band?: "stretch" | "match" | "safe" | "low_priority" | null;
  next_action?: string | null;
  notes?: string | null;
  latest_revision?: JobRevision | null;
  analysis?: JobStructured | null;
  requirements?: Requirement[];
  matches?: Requirement[];
  version: number;
  created_at?: string;
  updated_at?: string;
}

export interface ProjectField {
  key: ProjectFieldKey;
  label: string;
  value: string | null;
  status: EvidenceStatus;
  source_refs: SourceRef[];
  missing_evidence?: string[];
}

export interface ProjectRevision {
  id: string;
  revision_no: number;
  fields: Record<string, string | null> | ProjectField[];
  field_status: Record<string, EvidenceStatus>;
  evidence_refs?: SourceRef[];
  confirmed_at?: string | null;
}

export interface Readiness {
  is_ready: boolean;
  required_completed: number;
  evidence_count: number;
  open_high_risk_gaps: number;
}

export interface ProjectGap {
  id: string;
  type: string;
  severity: "critical" | "high" | "medium" | "low";
  message: string;
  status: string;
  source_refs?: SourceRef[];
}

export interface EvidenceItem {
  id: string;
  field_key: ProjectFieldKey;
  type: string;
  title: string;
  content?: string | null;
  source_url?: string | null;
  created_at?: string;
}

export interface ProjectDetail {
  id: string;
  title: string;
  status: "draft" | "ready" | "archived";
  readiness: Readiness | string;
  latest_revision?: ProjectRevision | null;
  fields?: ProjectField[];
  field_status?: Record<string, EvidenceStatus>;
  evidence?: EvidenceItem[];
  gaps?: ProjectGap[];
  version: number;
  created_at?: string;
  updated_at?: string;
}

export interface NarrativeResult {
  summary_points: string[];
  star_outline: {
    situation?: string[];
    task?: string[];
    action?: string[];
    result?: string[];
  };
  decision_points: string[];
  evidence_points: string[];
  tradeoff_or_failure?: string | null;
  likely_followups: string[];
  role_mapping: string[];
  model_source?: string;
  disclaimer?: string;
}

export interface Question {
  id: string;
  text: string;
  intent: string;
  source_refs: SourceRef[];
  followup_depth: number;
  question_no?: number;
  status?: string;
}

export interface PracticeSession {
  id: string;
  status: string;
  scope: string;
  round: string;
  duration_minutes: number;
  pressure: string;
  answered_count: number;
  current_question: Question | null;
  elapsed_seconds?: number;
  transcript?: Array<{
    question: Question;
    answer?: string | null;
    skipped?: boolean;
  }>;
  job?: Pick<JobDetail, "id" | "title" | "company"> | null;
  project?: Pick<ProjectDetail, "id" | "title"> | null;
  job_id?: string | null;
  project_id?: string | null;
  snapshot?: Record<string, unknown>;
}

export interface PracticeAnswerResult {
  decision: "ask_followup" | "move_next" | "end_session" | "duplicate" | string;
  evaluation?: {
    overall_score?: number | null;
    confidence?: "low" | "medium" | "high";
    best_next_action?: string;
  };
  next_question: Question | null;
  session: PracticeSession;
}

export interface DiscoveryRequirement {
  requirement: string;
  competency?: string | null;
  status: MatchStatus;
  label: string;
  source_ref?: string | null;
  material_label?: string | null;
  explanation: string;
}

export interface DiscoveryJob {
  id: string;
  title: string;
  company: string;
  city: string[];
  employment_type: string;
  experience_text?: string | null;
  role_family: string;
  source_id: string;
  source_type: string;
  source_url: string;
  published_at?: string | null;
  accessed_at: string;
  band: "match" | "stretch" | "low_priority";
  matched_count: number;
  requirements: DiscoveryRequirement[];
  gaps: string[];
  company_reason: string;
  mode: "local_rule" | "byok";
  degraded: boolean;
}

export interface DiscoveryCompany {
  company: string;
  job_count: number;
  matched_job_count: number;
  reason: string;
}

export interface DiscoveryResult {
  items: DiscoveryJob[];
  companies: DiscoveryCompany[];
  total: number;
  threshold_explanation: string;
  mode: "local_rule" | "byok";
  degraded: boolean;
  source_notice: string;
  model_name?: string;
}

export interface DimensionScore {
  dimension: string;
  level: number | null;
  reason: string;
  source_refs?: SourceRef[];
  confidence?: "low" | "medium" | "high";
}

export interface ReportQuestion {
  question_id: string;
  question: string;
  answer: string;
  observation: string;
  suggestion: string;
  dimensions: DimensionScore[];
  evidence_gaps?: string[];
  source_refs?: SourceRef[];
}

export interface ActionItem {
  id: string;
  title: string;
  type: string;
  priority: number;
  status: "open" | "completed" | string;
  project_revision_id?: string | null;
}

export interface Report {
  id: string;
  session_id: string;
  status: string;
  overall: {
    practice_score: number | null;
    confidence: "low" | "medium" | "high";
    confidence_reason?: string;
    disclaimer: string;
  };
  summary?: string;
  dimension_scores: DimensionScore[];
  questions: ReportQuestion[];
  action_items: ActionItem[];
  uncovered_areas?: string[];
  snapshot?: Record<string, unknown>;
  prompt_version?: string;
  model_source?: string;
  generated_at?: string;
}

export interface ModelConfig {
  mode: "local_rule" | "builtin" | "byok" | string;
  provider?: string | null;
  base_url?: string | null;
  model_name?: string | null;
  model_label?: string | null;
  api_key_masked?: string | null;
  masked_key?: string | null;
  has_api_key?: boolean;
  builtin_available?: boolean;
  status?: string;
  version?: number;
  quota?: { remaining?: number; total?: number } | null;
}

export interface JobList {
  items: JobDetail[];
  next_cursor?: string | null;
}

export interface ProjectList {
  items: ProjectDetail[];
  next_cursor?: string | null;
}

export interface PracticeList {
  items: PracticeSession[];
  next_cursor?: string | null;
}

export interface ReportList {
  items: Report[];
  next_cursor?: string | null;
}

export interface ResumeGap {
  requirement: string;
  status: string;
  reason: string;
  action: string;
}

export interface ResumePolishResult {
  id: string;
  company: string;
  job_title: string;
  original_text: string;
  job_text: string;
  polished_text: string;
  selected_text: string;
  gaps: ResumeGap[];
  mode: "local_rule" | "byok" | string;
  status: string;
  degraded?: boolean;
  fallback_reason?: string | null;
}

export interface ApplicationDetail extends JobDetail {
  resume_id?: string;
  polish_id?: string;
  resume_text?: string;
}

export interface InterviewMessage {
  role: "user" | "assistant";
  phase: string;
  content: string;
}

export interface InterviewConversation {
  id: string;
  job_id: string;
  company: string;
  job_title: string;
  phase: string;
  status: string;
  messages: InterviewMessage[];
  summary: Record<string, unknown>;
  model_name?: string | null;
  mode?: string;
  degraded?: boolean;
  fallback_reason?: string | null;
}

export interface DeepDiveRecord {
  id: string;
  company: string;
  job_title: string;
  messages: InterviewMessage[];
  summary: Record<string, unknown>;
}
