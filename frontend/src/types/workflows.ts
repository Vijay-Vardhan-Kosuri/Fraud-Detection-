export interface InvestigationSummary {
  id: string;
  case_number: string;
  priority: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  status: string;
  outcome: string;
}

export interface ComplianceReviewSummary {
  id: string;
  review_code: string;
  decision: "PENDING" | "APPROVED" | "REJECTED" | "SAR_FILED";
  is_finalized: boolean;
}
