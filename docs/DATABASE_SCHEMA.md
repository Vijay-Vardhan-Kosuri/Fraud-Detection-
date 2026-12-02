# FraudGuard — Database Schema Documentation (MySQL 8.0)

All tables use `utf8mb4` encoding, strict SQL mode, UUID primary keys (except `users` BigAutoField), foreign keys, unique constraints, and composite indexes for institution-isolated queries.

## Core & RBAC Tables
- **`institutions`**: Registered banks, fintechs, and PSPs (`code` unique, `risk_threshold_medium/high/critical`, `status`).
- **`users`**: Custom `AbstractUser` (`email` unique login identifier, `primary_role`, `institution_id`, `failed_login_attempts`, `locked_until`, `last_login_ip`).
- **`roles`**, **`permissions`**, **`role_permissions`**, **`user_roles`**, **`permission_change_history`**: Normalized RBAC permission matrix and change history.
- **`login_activities`**, **`password_reset_tokens`**, **`system_settings`**: Security telemetry, hashed reset tokens, and platform-wide settings.

## Transactions & Customer Analytics
- **`customers`**: Unique `(institution_id, customer_id)`, behavioral baseline aggregates (`avg/max/min/std_transaction_amount`, `preferred_locations`, `preferred_merchants`, `known_devices`, `risk_tier`, `is_flagged`, `is_synthetic`).
- **`bank_accounts`**: Masked account references linked to `customers`.
- **`transaction_imports`**: Batch import metadata (`total_rows`, `imported_rows`, `duplicate_rows`, `invalid_rows`, `alerts_generated`, `column_mapping`, `validation_errors`).
- **`transactions`**: Unique `(institution_id, transaction_id)`, composite indexes on `(institution_id, timestamp)`, `(institution_id, risk_level)`, `(customer_id, timestamp)`, `fraud_risk_score`, `risk_level`, `fraud_classification`, nullable `ground_truth_label`, `is_synthetic`.

## Detection & Data Science
- **`fraud_detection_rules`**: Global (`institution_id IS NULL`) or institution-scoped rules with `min_global_limit` and `max_global_limit`.
- **`model_configurations`**: Active status, hyperparameters, SMOTE toggle, and aggregation weights per model (`ISOLATION_FOREST`, `RANDOM_FOREST`, `XGBOOST`, `COMBINED_ENSEMBLE`).
- **`model_training_runs`**: Versioned training runs recording `split_strategy`, `smote_applied_on_train_only`, `labeled_count`, `fraud_count`, and artifact path.
- **`model_evaluation_results`**: Train / Validation / Test split metrics (`accuracy`, `precision`, `recall`, `f1_score`, `roc_auc`, `pr_auc`, `false_positive_rate`, `false_negative_rate`, `confusion_matrix`, `roc_curve`, `pr_curve`, `feature_importance`, `shap_summary`).
- **`fraud_risk_assessments`**: One-to-one with `transactions`; stores component scores, `triggered_rules`, `suspicious_indicators`, `shap_contributions`, and `explanation_text`.
- **`fraud_alerts`**: One-to-one with flagged `transactions`; severity, status, `assigned_to`, `analyst_comment`, `reviewed_at`.

## Investigations, Compliance, Audit & Notifications
- **`investigations`**, **`investigation_notes`**, **`investigation_evidence`**, **`investigation_history`**: Full case lifecycle and immutable timeline.
- **`compliance_reviews`**: One-to-one with escalated `investigations`; `aml_indicators`, `decision`, `regulatory_reference`, `is_finalized`.
- **`notifications`**: Targeted per-user read/unread alerts.
- **`audit_logs`**: Append-only security and compliance event ledger.

## Verification
All schemas verified via Django 6 migrations and strict MySQL utf8mb4 settings.
