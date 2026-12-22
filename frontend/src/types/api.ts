export interface IntegrityWarning {
  severity?: 'info' | 'warning' | 'error' | 'critical' | string;
  code?: string;
  title?: string;
  detail?: string;
}

export interface HealthResponse {
  status: string;
  service?: string;
  dataset_available?: boolean;
  dataset_dir?: string;
  artifacts?: Record<string, boolean | string | null>;
  sqlite_ready?: boolean;
  timestamp?: string;
}

export interface MaintenanceBreakdownItem {
  notification_type: string;
  train_count: number;
  val_count: number;
  total_count: number;
}

export interface RiskTierPolicy {
  policy_type: string;
  score_type?: string;
  description?: string;
  critical_max_rank: number;
  high_max_rank: number;
  medium_max_rank: number;
  tiers: Array<{
    category: string;
    rank_range: string;
    action: string;
  }>;
}

export interface OverviewResponse {
  dataset_available?: boolean;
  data_integrity_status?: 'limited' | 'verified' | 'blocked' | string;
  data_integrity_warnings?: IntegrityWarning[];
  counts?: {
    dt_master_rows?: number | null;
    dt_peak_loading_rows?: number | null;
    train_maintenance_rows?: number | null;
    val_maintenance_rows?: number | null;
    total_maintenance_rows?: number | null;
    total_failure_events?: number | null;
    unique_maintenance_ids?: number | null;
    null_maintenance_id_rows?: number | null;
    prediction_candidates?: number | null;
    high_risk_count?: number | null;
    medium_risk_count?: number | null;
    low_risk_count?: number | null;
  };
  maintenance_breakdown?: MaintenanceBreakdownItem[];
  risk_summary?: {
    scoring_available?: boolean;
    scoring_source?: string | null;
    high_risk_count?: number | null;
    medium_risk_count?: number | null;
    low_risk_count?: number | null;
    candidate_count?: number | null;
  };
  model_summary?: {
    model_available?: boolean;
    selected_model?: string | null;
    score_type?: string | null;
    score_calibration_note?: string | null;
    validation_average_precision?: number | null;
    validation_roc_auc?: number | null;
    hidden_test_labels_available?: boolean;
  };
  risk_tier_policy?: RiskTierPolicy;
  artifacts_status?: Record<string, boolean | string | null>;
}

export interface TransformerRankingItem {
  rank?: number | null;
  transformer_id: string;
  id_type?: string | null;
  window_start?: string | null;
  window_end?: string | null;
  risk_score?: number | null;
  risk_category?: string | null;
  predicted_label?: number | string | null;
  notification_count?: number | null;
  failure_count?: number | null;
  preventive_count?: number | null;
  last_event_date?: string | null;
  data_completeness?: number | string | null;
  has_master_join?: boolean;
  has_loading_join?: boolean;
}

export interface RankingsResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages?: number;
  scoring_available?: boolean;
  scoring_source?: string | null;
  risk_tier_policy?: RiskTierPolicy;
  integrity_note?: string | null;
  items: TransformerRankingItem[];
}

export interface ExplanationFeature {
  feature: string;
  value?: string | number | null;
  contribution?: number | null;
  impact?: number | null;
  importance?: number | null;
  shap_value?: number | null;
}

export interface MaintenanceHistoryItem {
  split?: string | null;
  notification_type?: string | null;
  notif_date?: string | null;
  malfunct_start?: string | null;
  malfunct_end?: string | null;
  notification_text?: string | null;
  functional_location_text?: string | null;
  equipment_text?: string | null;
  parts_serviced?: string | null;
}

export interface InspectionRecord {
  id?: number;
  transformer_id: string;
  priority: string;
  status?: string | null;
  recommended_action?: string | null;
  inspector_name?: string | null;
  notes?: string | null;
  created_at?: string | null;
}

export interface TransformerProfileResponse {
  transformer_id: string;
  id_type?: string | null;
  found_in_candidates?: boolean;
  found_in_maintenance?: boolean;
  found_in_master?: boolean;
  window_start?: string | null;
  window_end?: string | null;
  risk_score?: number | null;
  risk_category?: string | null;
  rank?: number | null;
  predicted_label?: number | string | null;
  attributes?: Record<string, string | number | boolean | null>;
  maintenance_history: MaintenanceHistoryItem[];
  explanation?: {
    available?: boolean;
    source?: string | null;
    features?: ExplanationFeature[];
  };
  missing_data_warnings: string[];
  inspections?: InspectionRecord[];
}

export interface AnalyticsResponse {
  event_distribution?: Array<Record<string, unknown>>;
  monthly_events?: Array<Record<string, unknown>>;
  loading_band_distribution?: Array<Record<string, unknown>>;
  risk_histogram?: Array<Record<string, unknown>>;
  feature_importance?: Array<Record<string, unknown>>;
  pr_curve?: Array<Record<string, unknown>>;
  roc_curve?: Array<Record<string, unknown>>;
  top_parts_serviced?: Array<Record<string, unknown>>;
  notes?: string[];
}

export interface ModelResponse {
  model_available?: boolean;
  selected_model?: string | null;
  problem_framing?: string | null;
  feature_count?: number | null;
  feature_columns?: string[];
  validation_metrics?: Record<string, number | string | null>;
  hidden_test_status?:
    | string
    | {
        status?: string;
        message?: string;
        labels_available?: boolean;
      };
  algorithm_comparison?: Array<Record<string, unknown>>;
  metadata?: Record<string, unknown>;
  risk_tier_policy?: RiskTierPolicy;
  artifacts?: Record<string, boolean | string | null>;
}

export interface PredictResponse {
  status?: string;
  source?: string | null;
  candidate_count?: number;
  scored_count?: number;
  high_risk_count?: number;
  medium_risk_count?: number;
  low_risk_count?: number;
  message?: string | null;
  predictions: TransformerRankingItem[];
}

export interface DataSummaryResponse {
  dataset_dir?: string;
  dataset_available?: boolean;
  data_integrity_status?: string;
  data_integrity_warnings?: IntegrityWarning[];
  tables?: Array<Record<string, unknown>>;
  reports?: Array<Record<string, unknown>>;
  markdown_reports?: Array<Record<string, unknown>>;
  recent_uploads?: Array<Record<string, unknown>>;
}

export interface DataUploadResponse {
  status?: string;
  filename?: string;
  dataset_overwritten?: boolean;
  rows?: number;
  columns?: number;
  schema_valid?: boolean;
  missing_columns?: string[];
  extra_columns?: string[];
  null_counts?: Record<string, number>;
  duplicate_rows?: number;
  preview?: Array<Record<string, unknown>>;
  message?: string;
  warnings?: string[];
}

export interface AuditLogItem {
  id?: number;
  action: string;
  entity_type?: string | null;
  entity_id?: string | null;
  actor?: string | null;
  details?: string | Record<string, unknown> | null;
  created_at?: string | null;
}
