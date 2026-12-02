export type RoleCode =
  | 'SUPER_ADMIN'
  | 'INSTITUTION_ADMIN'
  | 'FRAUD_ANALYST'
  | 'FRAUD_INVESTIGATION_OFFICER'
  | 'COMPLIANCE_OFFICER'
  | 'AUDITOR';

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  institution: string | null;
  institution_name: string;
  institution_code: string;
  primary_role: RoleCode;
  department: string;
  phone: string;
  is_active: boolean;
  last_login: string | null;
  last_login_ip: string | null;
  failed_login_attempts: number;
  created_at: string;
  effective_permissions: string[];
}

export interface Institution {
  id: string;
  name: string;
  code: string;
  institution_type: string;
  country: string;
  regulatory_license: string;
  contact_email: string;
  contact_phone: string;
  default_currency: string;
  risk_threshold_medium: number;
  risk_threshold_high: number;
  risk_threshold_critical: number;
  status: string;
  user_count: number;
  transaction_count: number;
  suspicious_count: number;
  created_at: string;
}

export interface RiskAssessment {
  overall_score: number;
  risk_classification: string;
  rule_score: number;
  isolation_forest_score: number;
  isolation_forest_is_anomaly: boolean;
  random_forest_prob: number | null;
  xgboost_prob: number | null;
  aggregation_method: string;
  triggered_rules: Array<{
    rule_id: string;
    name: string;
    rule_type: string;
    severity: string;
    weight_points: number;
    reason: string;
  }>;
  suspicious_indicators: string[];
  shap_contributions: Array<{
    feature: string;
    value: number;
    shap_impact: number;
  }>;
  explanation_text: string;
  model_version: string;
}

export interface TransactionRecord {
  id: string;
  institution: string;
  institution_name: string;
  institution_code: string;
  customer: string;
  customer_code: string;
  customer_name: string;
  transaction_id: string;
  amount: string;
  currency: string;
  timestamp: string;
  transaction_type: string;
  payment_method: string;
  merchant_category: string;
  merchant_name: string;
  origin_location: string;
  destination_location: string;
  device_id: string;
  ip_address: string | null;
  account_age_days: number;
  customer_historical_avg: string;
  status: string;
  is_failed_attempt: boolean;
  fraud_risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  fraud_classification: string;
  ground_truth_label: number | null;
  is_synthetic: boolean;
  alert_id: string | null;
  risk_assessment: RiskAssessment | null;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface NotificationItem {
  id: string;
  category: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL';
  title: string;
  message: string;
  link: string;
  is_read: boolean;
  created_at: string;
}
