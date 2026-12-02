# Developer 2 (Backend Engineer) — Pull Requests & Commits Plan
**Scope:** REST API Endpoints, Serializers, CSV/Excel Validation & Import Service, Investigations, Compliance, Reporting/Exports & E2E Tests
**Branch Prefix:** `be/*` | **Total:** **35 Pull Requests** & **42 Meaningful Commits**

---

## Sprint 1: Core Routing, User/Institution APIs & Audit Helpers (PR-B01 to PR-B09)

### `PR-B01` | Branch: `be/core/root-urls-and-health`
- **PR Title:** Configure versioned `/api/v1/` URL routing and public API health endpoint
- **Files:** `backend/fraudguard_project/urls.py`
- **Commits:**
  - `C-B01`: `feat(api): configure /api/v1/ root router and /api/v1/health/ liveness endpoint`

### `PR-B02` | Branch: `be/accounts/user-and-role-serializers`
- **PR Title:** Create User, UserCreate, Role, Permission, and LoginActivity DRF serializers
- **Files:** `backend/apps/accounts/serializers.py`
- **Commits:**
  - `C-B02`: `feat(api): add UserSerializer with effective_permissions and password-validated UserCreateSerializer`
  - `C-B03`: `feat(api): add RoleSerializer, PermissionSerializer, and PermissionChangeHistorySerializer`

### `PR-B03` | Branch: `be/accounts/user-management-viewset`
- **PR Title:** Implement UserViewSet with Super Admin vs Institution Admin provisioning guards
- **Files:** `backend/apps/accounts/views.py`, `backend/apps/accounts/urls.py`
- **Commits:**
  - `C-B04`: `feat(api): add UserViewSet with tenant isolation and toggle_active endpoint`
  - `C-B05`: `security(api): block Institution Admins from creating Super Admins or cross-tenant users`

### `PR-B04` | Branch: `be/accounts/role-permission-endpoints`
- **PR Title:** Expose RoleViewSet, PermissionViewSet, LoginActivityViewSet, and PermissionChangeHistoryViewSet
- **Files:** `backend/apps/accounts/views.py`, `backend/apps/accounts/urls.py`
- **Commits:**
  - `C-B06`: `feat(api): add RoleViewSet update_permissions action and security history endpoints`

### `PR-B05` | Branch: `be/institutions/institution-crud-api`
- **PR Title:** Implement InstitutionSerializer and tenant-scoped InstitutionViewSet
- **Files:** `backend/apps/institutions/serializers.py`, `backend/apps/institutions/views.py`, `backend/apps/institutions/urls.py`
- **Commits:**
  - `C-B07`: `feat(api): add InstitutionViewSet with user, transaction, and suspicious count aggregations`

### `PR-B06` | Branch: `be/institutions/threshold-guardrails`
- **PR Title:** Restrict Institution Admin updates to risk threshold and contact fields
- **Files:** `backend/apps/institutions/views.py`
- **Commits:**
  - `C-B08`: `security(api): limit Institution Admin edits to risk thresholds within own institution`

### `PR-B07` | Branch: `be/audit/audit-log-service-and-api`
- **PR Title:** Implement record_audit_log utility and read-only AuditLogViewSet
- **Files:** `backend/apps/audit/utils.py`, `backend/apps/audit/serializers.py`, `backend/apps/audit/views.py`, `backend/apps/audit/urls.py`
- **Commits:**
  - `C-B09`: `feat(audit): implement record_audit_log helper and immutable ReadOnlyModelViewSet for audit logs`

### `PR-B08` | Branch: `be/notifications/notifications-api`
- **PR Title:** Add NotificationSerializer and NotificationViewSet with read/unread actions
- **Files:** `backend/apps/notifications/serializers.py`, `backend/apps/notifications/views.py`, `backend/apps/notifications/urls.py`
- **Commits:**
  - `C-B10`: `feat(api): add NotificationViewSet with unread_count, mark_read, and mark_all_read endpoints`

### `PR-B09` | Branch: `be/accounts/auth-urls-wiring`
- **PR Title:** Wire JWT login, logout, refresh, profile, change-password, and reset endpoints
- **Files:** `backend/apps/accounts/urls.py`
- **Commits:**
  - `C-B11`: `feat(api): connect auth REST endpoints and SimpleJWT TokenRefreshView`

---

## Sprint 2: Transaction Ingestion, Filtering, Customer Behavior & Rules APIs (PR-B10 to PR-B18)

### `PR-B10` | Branch: `be/transactions/upload-reader-and-sanitization`
- **PR Title:** Build CSV/Excel file parser, extension/size guard, and CSV injection sanitizer
- **Files:** `backend/apps/transactions/services.py`
- **Commits:**
  - `C-B12`: `security(tx): validate upload extensions/size and sanitize CSV formula prefixes`

### `PR-B11` | Branch: `be/transactions/column-mapping-and-preview`
- **PR Title:** Implement dataset preview endpoint with missing-value analysis and column inference
- **Files:** `backend/apps/transactions/services.py`
- **Commits:**
  - `C-B13`: `feat(tx): implement infer_column_mapping and preview_upload_dataset helper`

### `PR-B12` | Branch: `be/transactions/import-validation-pipeline`
- **PR Title:** Implement full import_transactions_dataset service with deduplication and scoring
- **Files:** `backend/apps/transactions/services.py`
- **Commits:**
  - `C-B14`: `feat(tx): validate amounts/timestamps, skip duplicate IDs, and trigger risk scoring on import`
  - `C-B15`: `feat(tx): recalculate customer behavioral baselines after batch import`

### `PR-B13` | Branch: `be/transactions/serializers-and-filters`
- **PR Title:** Add TransactionSerializer, CustomerSerializer, and multi-criteria TransactionFilter
- **Files:** `backend/apps/transactions/serializers.py`, `backend/apps/transactions/views.py`
- **Commits:**
  - `C-B16`: `feat(api): add TransactionFilter supporting date, amount range, method, location, and risk level`

### `PR-B14` | Branch: `be/transactions/live-create-and-rescore`
- **PR Title:** Implement TransactionViewSet live transaction scoring, import endpoints, and CSV downloads
- **Files:** `backend/apps/transactions/views.py`, `backend/apps/transactions/urls.py`
- **Commits:**
  - `C-B17`: `feat(api): add TransactionViewSet create, rescore, preview_import, and import_dataset actions`
  - `C-B18`: `feat(api): add download_template and download_sample_csv endpoints with ImportRateThrottle`

### `PR-B15` | Branch: `be/customers/behavior-analytics-api`
- **PR Title:** Implement CustomerViewSet behavior_analytics endpoint with daily/weekly/monthly series
- **Files:** `backend/apps/transactions/views.py`
- **Commits:**
  - `C-B19`: `feat(api): add customer spending series, location/payment distributions, and anomaly endpoint`

### `PR-B16` | Branch: `be/detection/rules-crud-and-bounds`
- **PR Title:** Implement FraudDetectionRuleViewSet enforcing Super Admin min/max limits
- **Files:** `backend/apps/detection/serializers.py`, `backend/apps/detection/views.py`
- **Commits:**
  - `C-B20`: `feat(api): implement FraudDetectionRuleViewSet with institution boundary validation`

### `PR-B17` | Branch: `be/detection/alerts-triage-api`
- **PR Title:** Build FraudAlertViewSet with assign, mark_reviewed, add_comment, and escalate actions
- **Files:** `backend/apps/detection/views.py`, `backend/apps/detection/urls.py`
- **Commits:**
  - `C-B21`: `feat(api): implement FraudAlertViewSet triage workflow and cross-tenant assignment guard`

### `PR-B18` | Branch: `be/detection/alert-to-investigation-bridge`
- **PR Title:** Add create_investigation action linking FraudAlerts to Investigation cases
- **Files:** `backend/apps/detection/views.py`
- **Commits:**
  - `C-B22`: `feat(api): implement _create_investigation_from_alert and duplicate case guard`

---

## Sprint 3: ML Analytics APIs, Investigation Cases & Compliance Workflows (PR-B19 to PR-B27)

### `PR-B19` | Branch: `be/detection/model-config-and-analytics-api`
- **PR Title:** Implement ModelConfigurationViewSet and ModelAnalyticsViewSet
- **Files:** `backend/apps/detection/serializers.py`, `backend/apps/detection/views.py`, `backend/apps/detection/urls.py`
- **Commits:**
  - `C-B23`: `feat(api): expose model summary, training runs, toggle_active, and Super Admin train trigger`

### `PR-B20` | Branch: `be/investigations/case-serializers`
- **PR Title:** Create Investigation, Note, Evidence, and History nested serializers
- **Files:** `backend/apps/investigations/serializers.py`
- **Commits:**
  - `C-B24`: `feat(api): add InvestigationSerializer with nested notes, evidence, timeline, and compliance status`

### `PR-B21` | Branch: `be/investigations/case-lifecycle-api`
- **PR Title:** Build InvestigationViewSet with officer assignment and status transition logging
- **Files:** `backend/apps/investigations/views.py`, `backend/apps/investigations/urls.py`
- **Commits:**
  - `C-B25`: `feat(api): implement assign and update_status endpoints with InvestigationHistory audit trail`

### `PR-B22` | Branch: `be/investigations/notes-and-evidence-upload`
- **PR Title:** Add investigation notes and validated evidence file attachment endpoints
- **Files:** `backend/apps/investigations/views.py`
- **Commits:**
  - `C-B26`: `security(api): validate evidence file extensions and 10MB limit in upload_evidence`
  - `C-B27`: `feat(api): auto-transition case to UNDER_INVESTIGATION when analyst/officer adds findings`

### `PR-B23` | Branch: `be/investigations/decision-and-escalation`
- **PR Title:** Implement submit_decision and escalate endpoints syncing Transaction and Customer flags
- **Files:** `backend/apps/investigations/views.py`
- **Commits:**
  - `C-B28`: `feat(api): implement submit_decision updating ground_truth_label, customer flag, and alert status`
  - `C-B29`: `feat(api): implement escalate action auto-creating ComplianceReview and notifying officers`

### `PR-B24` | Branch: `be/compliance/compliance-review-api`
- **PR Title:** Implement ComplianceReviewViewSet for AML review and SAR finalization
- **Files:** `backend/apps/compliance/serializers.py`, `backend/apps/compliance/views.py`, `backend/apps/compliance/urls.py`
- **Commits:**
  - `C-B30`: `feat(api): build ComplianceReviewViewSet with APPROVED, REJECTED, and SAR_FILED outcomes`

### `PR-B25` | Branch: `be/analytics/role-executive-dashboards`
- **PR Title:** Implement DashboardView computing live DB metrics for all 6 user roles
- **Files:** `backend/apps/analytics/views.py`, `backend/apps/analytics/urls.py`
- **Commits:**
  - `C-B31`: `feat(analytics): compute live KPIs, trends, and risk distributions per role in DashboardView`
  - `C-B32`: `feat(analytics): add institution breakdown and test-split ML benchmark series for Super Admin`

### `PR-B26` | Branch: `be/analytics/report-catalog-queries`
- **PR Title:** Implement 10 parameterized report generators in reports.py
- **Files:** `backend/apps/analytics/reports.py`
- **Commits:**
  - `C-B33`: `feat(reports): implement generate_report_rows for 10 financial, fraud, ML, compliance, and audit reports`

### `PR-B27` | Branch: `be/analytics/csv-excel-pdf-exports`
- **PR Title:** Build ReportSummaryView and ReportExportView supporting CSV, OpenPyXL Excel, and ReportLab PDF
- **Files:** `backend/apps/analytics/reports.py`, `backend/apps/analytics/views.py`
- **Commits:**
  - `C-B34`: `feat(reports): implement export_csv_response, export_excel_response, and export_pdf_response`

---

## Sprint 4: Platform Health, Security Testing & API Documentation (PR-B28 to PR-B35)

### `PR-B28` | Branch: `be/analytics/system-health-and-settings`
- **PR Title:** Implement Super Admin SystemHealthView and SystemSettingsView endpoints
- **Files:** `backend/apps/analytics/views.py`, `backend/apps/analytics/urls.py`
- **Commits:**
  - `C-B35`: `feat(api): add database ping, failed login telemetry, and runtime SystemSetting endpoints`

### `PR-B29` | Branch: `be/security/auditor-report-export-fix`
- **PR Title:** Allow read-only Auditor POST to ReportExportView while keeping all writes blocked
- **Files:** `backend/apps/analytics/views.py`
- **Commits:**
  - `C-B36`: `fix(rbac): set allow_auditor_write=True exclusively on read-only ReportExportView`

### `PR-B30` | Branch: `be/tests/role-auth-and-dashboard-tests`
- **PR Title:** Add automated test verifying all 6 role logins and dashboard payloads
- **Files:** `backend/tests/test_end_to_end.py`, `backend/tests/__init__.py`, `backend/pytest.ini`
- **Commits:**
  - `C-B37`: `test(rbac): verify JWT authentication and live dashboard responses for all 6 user roles`

### `PR-B31` | Branch: `be/tests/unauthorized-access-matrix`
- **PR Title:** Add negative RBAC & tenant isolation test suite
- **Files:** `backend/tests/test_end_to_end.py`
- **Commits:**
  - `C-B38`: `test(security): assert Analyst, Auditor, Compliance, and cross-institution access restrictions`

### `PR-B32` | Branch: `be/tests/full-14-step-workflow-test`
- **PR Title:** Implement 14-step E2E integration test from institution creation through SAR filing & exports
- **Files:** `backend/tests/test_end_to_end.py`
- **Commits:**
  - `C-B39`: `test(e2e): verify institution onboarding, CSV import, scoring, case, SAR, and CSV/XLSX/PDF export`

### `PR-B33` | Branch: `be/tests/throttle-cache-isolation`
- **PR Title:** Clear DRF throttle cache between test cases for deterministic CI execution
- **Files:** `backend/tests/test_end_to_end.py`
- **Commits:**
  - `C-B40`: `fix(test): clear Django cache in setUp to prevent cross-test rate-limit collisions`

### `PR-B34` | Branch: `be/audit/import-and-export-audit-hooks`
- **PR Title:** Ensure dataset imports, rescoring, and report exports emit AuditLog entries
- **Files:** `backend/apps/transactions/views.py`, `backend/apps/analytics/views.py`
- **Commits:**
  - `C-B41`: `security(audit): log TRANSACTION_DATASET_IMPORTED, TRANSACTION_RESCORED, and REPORT_EXPORTED`

### `PR-B35` | Branch: `be/docs/rest-api-documentation`
- **PR Title:** Author comprehensive REST API documentation for frontend and QA teams
- **Files:** `docs/API_DOCUMENTATION.md`
- **Commits:**
  - `C-B42`: `docs(api): document all /api/v1/ endpoints, RBAC permissions, and payload contracts`
