import type { InspectionPlan } from "./lib/planRooms";

export type EvidenceKind = "AUDIO_TAP" | "PHOTO" | "PHYSICAL_CONFIRM";
export type ControlState =
  | "PENDING"
  | "DEFERRED"
  | "INCOMPLETE"
  | "CONFORMANT"
  | "OBSERVED"
  | "NOT_APPLICABLE";
export type SyncState =
  | "PENDING"
  | "SYNCING"
  | "CONFIRMED"
  | "CONFLICT"
  | "RETRY_WAIT"
  | "AUTH_REQUIRED"
  | "NEEDS_REVIEW"
  | "DEAD_LETTER";

export interface SiteAssignment {
  site_id: string;
  site_name: string;
  manager_name: string;
  manager_channel: string;
}

export interface StepDef {
  step_code: string;
  order: number;
  title: string;
  capture_mode: string;
  required_evidence: EvidenceKind[];
  specialty: string;
  severity: "CRITICAL" | "HIGH";
  voice_prompt: string;
  tolerance_ref: string;
  remediation_template: string;
}

export interface ProtocolsPayload {
  protocol_version: string;
  project_name: string;
  site_assignments: Record<string, SiteAssignment>;
  rooms: Record<string, { room_name: string; steps: StepDef[] }>;
}

export interface ControlInstance {
  instance_id: string;
  session_id: string;
  room_code: string;
  room_label?: string | null;
  step_code: string;
  step_order: number;
  title: string;
  capture_mode: string;
  required_evidence: EvidenceKind[];
  specialty: string;
  severity: "CRITICAL" | "HIGH";
  voice_prompt: string;
  tolerance_ref: string;
  remediation_template: string;
  is_applicable: boolean;
  na_reason: string;
  control_state: ControlState;
  provided_evidence: EvidenceKind[];
  evidence_urls: Record<string, string>;
  deferred_reason: string;
}

export interface SessionMetrics {
  applicable_a: number;
  not_applicable_na: number;
  conformant_c: number;
  observed_o: number;
  evaluated_e: number;
  pending_p: number;
  completeness_pct: number | null;
  completeness_label: string;
  compliance_pct: number | null;
  compliance_label: string;
}

export interface Observation {
  observation_id: string;
  unit_id: string;
  room_code: string;
  room_label?: string | null;
  step_code: string;
  specialty: string;
  subcontractor_id: string;
  recommended_action: string;
  severity: "CRITICAL" | "HIGH";
  status: string;
  review_status: string;
  summary: string;
  inspector_note: string;
  acoustic_classification: string | null;
  local_comparison?: "SIMILAR" | "DIFFERENT" | "NO_REFERENCE" | null;
  reference_id?: string | null;
  evidence_before_url: string;
  evidence_after_url: string;
  evidence_pending: boolean;
  contract_match_verified: boolean;
  contract_code: string;
  clause_ref: string;
  reviewed_by: string | null;
  review_decision_note: string;
  delivery_status: string;
}

export interface ReportVersion {
  report_id: string;
  session_id: string;
  version_no: number;
  report_state: "PARTIAL" | "COMPLETE";
  site_id?: string;
  unit_id: string;
  room_codes: string[];
  plan?: InspectionPlan | null;
  inspector_id: string;
  protocol_version: string;
  recipient_name: string | null;
  recipient_channel?: string | null;
  recipient_warning: string | null;
  metrics: SessionMetrics;
  omitted_controls: Array<{
    instance_id: string;
    room_code: string;
    room_label?: string | null;
    step_code: string;
    title: string;
    control_state: string;
    missing_evidence?: string[];
    reason: string;
  }>;
  findings: Array<{
    observation_id: string;
    instance_id?: string | null;
    room_code?: string;
    room_label?: string | null;
    step_code: string;
    severity: string;
    review_status: string;
    evidence_pending: boolean;
    inspector_text: string;
    ai_indication: string | null;
    local_comparison?: "SIMILAR" | "DIFFERENT" | "NO_REFERENCE" | null;
    reference_id?: string | null;
    evidence_before_url?: string;
    evidence_after_url?: string;
    contract_verified: boolean;
    contract_code: string | null;
    clause_ref: string | null;
  }>;
  scope_limitation_note: string;
  delivery_status: string;
  created_at: string;
}

export interface DashboardUnitCard {
  unit_id: string;
  handover_status: "READY_FOR_HANDOVER" | "BLOCKED_FOR_HANDOVER";
  open_observations: number;
  open_critical: number;
  awaiting_validation: number;
  overdue_sla: number;
  completeness_pct: number | null;
  completeness_label: string;
  compliance_pct: number | null;
  compliance_label: string;
  latest_session_id: string | null;
  latest_session_status: string | null;
  latest_inspector_id: string | null;
  latest_updated_at: string | null;
  latest_report_id: string | null;
  latest_report_version: number | null;
  latest_report_state: "PARTIAL" | "COMPLETE" | null;
  blocking_summaries: string[];
  origin: "FIELD_INSPECTION" | "SEED_SYNTHETIC" | "MIXED";
}

export interface DashboardSpecialtyStat {
  specialty: string;
  open_count: number;
  critical_count: number;
  awaiting_validation_count: number;
  overdue_count: number;
  closed_count: number;
}

export interface DashboardPriorityAction extends Observation {
  sla_state: "ON_TRACK" | "DUE_SOON" | "OVERDUE" | "NO_SLA" | "CLOSED";
  elapsed_hours: number;
  remaining_hours: number | null;
  room_name: string;
  step_title: string;
  sla_hours?: number;
  created_at?: string;
}

export interface ManagerDashboardData {
  generated_at: string;
  site_id: string | null;
  site_name: string;
  include_seed: boolean;
  site_assignment: SiteAssignment | null;
  telegram_status: {
    enabled: boolean;
    dry_run: boolean;
    offline_mode: boolean;
    has_credentials: boolean;
    mode_label: string;
  };
  kpis: {
    total_units: number;
    ready_units: number;
    blocked_units: number;
    open_observations: number;
    open_critical: number;
    awaiting_human_validation: number;
    pending_review_only: number;
    reopened_count: number;
    overdue_sla: number;
    due_soon_sla: number;
    closed_verified: number;
    total_sessions: number;
    completed_sessions: number;
    partial_sessions: number;
    total_reports: number;
    reports_sent_telegram: number;
  };
  sla_breakdown: {
    on_track: number;
    due_soon: number;
    overdue: number;
    no_sla: number;
  };
  unit_cards: DashboardUnitCard[];
  by_specialty: DashboardSpecialtyStat[];
  priority_actions: DashboardPriorityAction[];
  recent_reports: ReportVersion[];
  scorecards: Array<Record<string, unknown>>;
  total_suggested_retention_clp: number;
  scope_note: string;
}

export interface SessionSnapshot {
  session: {
    session_id: string;
    site_id: string;
    unit_id: string;
    room_codes: string[];
    plan?: InspectionPlan | null;
    protocol_version: string;
    inspector_id: string;
    status: string;
    updated_at: string;
  };
  site_assignment: SiteAssignment | null;
  recipient_warning: string | null;
  metrics: SessionMetrics;
  next_control: ControlInstance | null;
  omitted_controls: ReportVersion["omitted_controls"];
  controls: ControlInstance[];
  observations: Observation[];
  reports: ReportVersion[];
}

export interface QueuedOperation {
  op_id: string;
  kind: "CREATE_SESSION" | "EVALUATE_CONTROL" | "CREATE_REPORT";
  session_id: string;
  instance_id?: string;
  payload: Record<string, string | boolean | string[] | InspectionPlan>;
  audio_blob?: Blob;
  photo_blob?: Blob;
  captured_at_local: string;
  seq?: number;
  sync_state: SyncState;
  last_error?: string;
  attempts?: number;
  retry_at?: number;
}
