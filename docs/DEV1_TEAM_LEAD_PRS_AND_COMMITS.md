# Developer 1 (Team Lead) — Pull Requests & Commits Plan
**Scope:** Database Architecture, Authentication & RBAC Core, Data Science / ML Pipeline, Background Processing & Seeding
**Branch Prefix:** `lead/*` | **Total:** **35 Pull Requests** & **42 Meaningful Commits**

---

## Sprint 1: Database Core & Authentication Foundation (PR-L01 to PR-L09)

### `PR-L01` | Branch: `lead/db/project-mysql-config`
- **PR Title:** Configure Django 6 project, PyMySQL driver, and environment-driven settings
- **Files:** `backend/fraudguard_project/__init__.py`, `backend/fraudguard_project/settings.py`, `backend/.env.example`, `backend/requirements.txt`
- **Commits:**
  - `C-L01`: `feat(core): initialize Django 6 settings with PyMySQL utf8mb4 MySQL 8.0 configuration`
  - `C-L02`: `chore(deps): pin DRF, SimpleJWT, Scikit-Learn, XGBoost, Imbalanced-Learn, SHAP, and ReportLab dependencies`

### `PR-L02` | Branch: `lead/db/abstract-core-and-settings`
- **PR Title:** Add UUID TimeStampedModel base class and SystemSetting model
- **Files:** `backend/apps/core/models.py`, `backend/apps/core/apps.py`
- **Commits:**
  - `C-L03`: `feat(db): create abstract TimeStampedModel with UUID primary keys and SystemSetting table`

### `PR-L03` | Branch: `lead/db/institutions-schema`
- **PR Title:** Design Institution schema with configurable risk thresholds and tenant metadata
- **Files:** `backend/apps/institutions/models.py`, `backend/apps/institutions/apps.py`
- **Commits:**
  - `C-L04`: `feat(db): add Institution model with regulatory license, status, and risk thresholds`

### `PR-L04` | Branch: `lead/auth/custom-user-model`
- **PR Title:** Implement email-based custom User model with lockout and institution foreign key
- **Files:** `backend/apps/accounts/models.py`
- **Commits:**
  - `C-L05`: `feat(auth): implement custom User model with failed login counters and lock timestamps`

### `PR-L05` | Branch: `lead/auth/rbac-tables-and-registry`
- **PR Title:** Add normalized Role, Permission, RolePermission, UserRole, and PermissionChangeHistory tables
- **Files:** `backend/apps/accounts/models.py`, `backend/apps/core/constants.py`
- **Commits:**
  - `C-L06`: `feat(rbac): define 6 enterprise roles and 29 granular permission codenames`
  - `C-L07`: `feat(db): add Role, Permission, RolePermission, UserRole, and PermissionChangeHistory models`

### `PR-L06` | Branch: `lead/auth/jwt-login-and-lockout`
- **PR Title:** Implement JWT LoginView with brute-force lockout and LoginActivity telemetry
- **Files:** `backend/apps/accounts/views.py`, `backend/apps/accounts/models.py`
- **Commits:**
  - `C-L08`: `feat(auth): implement JWT LoginView with account lockout and IP/User-Agent logging`

### `PR-L07` | Branch: `lead/auth/password-reset-and-profile`
- **PR Title:** Add PasswordResetToken model, forgot/reset password, change password, and logout blacklisting
- **Files:** `backend/apps/accounts/views.py`, `backend/apps/accounts/models.py`
- **Commits:**
  - `C-L09`: `security(auth): implement SHA-256 hashed PasswordResetToken and refresh token blacklisting`

### `PR-L08` | Branch: `lead/auth/rbac-permission-engine`
- **PR Title:** Enforce backend HasRBACPermission, Auditor read-only guard, and institution isolation helper
- **Files:** `backend/apps/core/permissions.py`, `backend/apps/core/middleware.py`
- **Commits:**
  - `C-L10`: `security(rbac): implement HasRBACPermission, Auditor write-block, and scope_queryset_by_institution`
  - `C-L11`: `security(http): add SecurityHeadersAndContextMiddleware for client IP and X-Frame-Options`

### `PR-L09` | Branch: `lead/db/audit-and-notifications-schema`
- **PR Title:** Create immutable AuditLog and Notification database schemas
- **Files:** `backend/apps/audit/models.py`, `backend/apps/notifications/models.py`
- **Commits:**
  - `C-L12`: `feat(db): add indexed AuditLog and Notification models for security and alert tracking`

---

## Sprint 2: Transaction Schemas, Rules & Unsupervised Detection (PR-L10 to PR-L18)

### `PR-L10` | Branch: `lead/db/customer-and-bank-account-schema`
- **PR Title:** Add Customer behavioral baseline and BankAccount models with institution uniqueness
- **Files:** `backend/apps/transactions/models.py`
- **Commits:**
  - `C-L13`: `feat(db): create Customer baseline profile and BankAccount tables with unique constraints`

### `PR-L11` | Branch: `lead/db/transaction-and-import-schema`
- **PR Title:** Create Transaction and TransactionImport models with composite MySQL query indexes
- **Files:** `backend/apps/transactions/models.py`
- **Commits:**
  - `C-L14`: `feat(db): add Transaction and TransactionImport models with institution/timestamp/risk indexes`

### `PR-L12` | Branch: `lead/db/detection-and-alert-schema`
- **PR Title:** Add FraudDetectionRule, FraudRiskAssessment, and FraudAlert models
- **Files:** `backend/apps/detection/models.py`
- **Commits:**
  - `C-L15`: `feat(db): design FraudDetectionRule, FraudRiskAssessment, and FraudAlert schemas`

### `PR-L13` | Branch: `lead/db/ml-tracking-schema`
- **PR Title:** Add ModelConfiguration, ModelTrainingRun, and ModelEvaluationResult schemas
- **Files:** `backend/apps/detection/models.py`
- **Commits:**
  - `C-L16`: `feat(db): create ML configuration, versioned training run, and evaluation metrics tables`

### `PR-L14` | Branch: `lead/db/investigations-and-compliance-schema`
- **PR Title:** Create Investigation, Note, Evidence, History, and ComplianceReview schemas
- **Files:** `backend/apps/investigations/models.py`, `backend/apps/compliance/models.py`
- **Commits:**
  - `C-L17`: `feat(db): add normalized investigation case management and compliance review schemas`

### `PR-L15` | Branch: `lead/ml/feature-engineering-pipeline`
- **PR Title:** Implement leakage-free transaction feature extractor relative to customer baselines
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L18`: `feat(ml): implement extract_feature_vector with spending ratios, z-scores, velocity, and risk maps`

### `PR-L16` | Branch: `lead/ml/rule-based-detection-engine`
- **PR Title:** Build configurable 8-rule behavioral fraud detection evaluator
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L19`: `feat(ml): implement evaluate_rules supporting amount ratio, velocity, geo, device, and off-hours rules`

### `PR-L17` | Branch: `lead/ml/isolation-forest-detector`
- **PR Title:** Integrate Isolation Forest unsupervised anomaly detector with StandardScaler calibration
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L20`: `feat(ml): add IsolationForest unsupervised anomaly scoring and joblib artifact persistence`

### `PR-L18` | Branch: `lead/db/initial-migrations-check`
- **PR Title:** Generate and verify Django database migrations across all 10 domain apps
- **Files:** `backend/apps/*/migrations/0001_initial.py`
- **Commits:**
  - `C-L21`: `chore(db): generate verified initial migrations for core, RBAC, transactions, detection, and cases`

---

## Sprint 3: Supervised ML, SMOTE, SHAP & Risk Aggregation (PR-L19 to PR-L27)

### `PR-L19` | Branch: `lead/ml/stratified-split-and-smote`
- **PR Title:** Implement stratified 70/15/15 Train/Validation/Test splitter with train-only SMOTE
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L22`: `feat(ml): enforce leakage-free stratified 70/15/15 split before train-only SMOTE oversampling`
  - `C-L23`: `fix(ml): skip supervised training cleanly with NO_LABELED_DATA when labels are absent`

### `PR-L20` | Branch: `lead/ml/random-forest-classifier`
- **PR Title:** Add balanced Random Forest supervised classifier and evaluation curves
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L24`: `feat(ml): integrate RandomForestClassifier with class_weight=balanced and feature importance`

### `PR-L21` | Branch: `lead/ml/xgboost-classifier`
- **PR Title:** Add XGBoost classifier with scale_pos_weight imbalance handling
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L25`: `feat(ml): integrate XGBClassifier with dynamic scale_pos_weight and comparative evaluation`

### `PR-L22` | Branch: `lead/ml/metrics-roc-pr-curves`
- **PR Title:** Compute Precision, Recall, F1, PR-AUC, ROC-AUC, FPR, FNR, and confusion matrices
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L26`: `feat(ml): implement _compute_metrics generating ROC/PR curves and confusion matrices per split`

### `PR-L23` | Branch: `lead/ml/shap-explainability`
- **PR Title:** Integrate SHAP TreeExplainer for global model summary and per-transaction attribution
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L27`: `feat(ml): add SHAP TreeExplainer global mean-abs summary and per-transaction top-6 contributions`

### `PR-L24` | Branch: `lead/ml/calibrated-risk-aggregation`
- **PR Title:** Implement documented Calibrated Weighted + Max-Signal Boost risk aggregator
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L28`: `feat(ml): implement aggregate_risk_score and 0-100 risk band classification`

### `PR-L25` | Branch: `lead/ml/live-scoring-and-alert-trigger`
- **PR Title:** Build atomic score_transaction pipeline creating assessments and FraudAlerts
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L29`: `feat(ml): build atomic score_transaction with explainable text and critical alert notifications`

### `PR-L26` | Branch: `lead/bg/batch-feature-optimization`
- **PR Title:** Optimize O(N) customer-grouped velocity lookback during batch model training
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L30`: `perf(bg): pre-group transactions by customer in build_feature_dataframe for fast batch training`

### `PR-L27` | Branch: `lead/bg/synthetic-dataset-seeder`
- **PR Title:** Create seed_fraudguard management command and synthetic CSV export
- **Files:** `backend/apps/core/management/commands/seed_fraudguard.py`, `sample_data/fraudguard_synthetic_transactions.csv`
- **Commits:**
  - `C-L31`: `feat(seed): add seed_fraudguard command seeding 6 roles, 2 institutions, and 300 synthetic tx`
  - `C-L32`: `feat(seed): export synthetic demonstration CSV dataset tagged with is_synthetic=True`

---

## Sprint 4: Background Processing, Security Hardening & Documentation (PR-L28 to PR-L35)

### `PR-L28` | Branch: `lead/bg/auto-model-training-on-seed`
- **PR Title:** Wire automated end-to-end model training and corpus scoring in background seed job
- **Files:** `backend/apps/core/management/commands/seed_fraudguard.py`
- **Commits:**
  - `C-L33`: `feat(bg): trigger train_models, score_transaction, and baseline recalculation in seed pipeline`

### `PR-L29` | Branch: `lead/auth/rate-limiting-config`
- **PR Title:** Configure DRF scoped rate throttling for login, password reset, and dataset uploads
- **Files:** `backend/fraudguard_project/settings.py`
- **Commits:**
  - `C-L34`: `security(auth): configure scoped rate limits for login, password_reset, and import_upload`

### `PR-L30` | Branch: `lead/auth/safe-exception-handler`
- **PR Title:** Implement centralized exception handler preventing sensitive error leakage
- **Files:** `backend/apps/core/exceptions.py`, `backend/apps/core/pagination.py`
- **Commits:**
  - `C-L35`: `security(core): add custom_exception_handler masking internal stack traces and StandardResultsSetPagination`

### `PR-L31` | Branch: `lead/bg/notification-dispatch-helper`
- **PR Title:** Build role-targeted and institution-scoped background notification dispatcher
- **Files:** `backend/apps/notifications/utils.py`
- **Commits:**
  - `C-L36`: `feat(bg): implement create_notification helper targeting active users by role and institution`

### `PR-L32` | Branch: `lead/db/strict-sql-mode-and-indexes`
- **PR Title:** Enforce MySQL STRICT_TRANS_TABLES mode and composite audit/transaction indexes
- **Files:** `backend/fraudguard_project/settings.py`, `backend/apps/audit/models.py`
- **Commits:**
  - `C-L37`: `perf(db): add composite audit_logs indexes and STRICT_TRANS_TABLES MySQL option`

### `PR-L33` | Branch: `lead/auth/user-role-assignment-sync`
- **PR Title:** Ensure RolePermission and UserRole sync cleanly with permission change audit history
- **Files:** `backend/apps/accounts/models.py`, `backend/apps/accounts/views.py`
- **Commits:**
  - `C-L38`: `fix(rbac): evaluate combined primary_role and UserRole permissions in get_effective_permissions`
  - `C-L39`: `feat(auth): record PermissionChangeHistory on role permission updates`

### `PR-L34` | Branch: `lead/bg/mpl-cache-and-artifact-dir`
- **PR Title:** Harden ML artifact storage path creation and cross-platform joblib persistence
- **Files:** `backend/apps/detection/ml_engine.py`
- **Commits:**
  - `C-L40`: `fix(bg): auto-create ML_ARTIFACTS_DIR safely before joblib serialization`

### `PR-L35` | Branch: `lead/docs/schema-and-install-docs`
- **PR Title:** Document normalized MySQL 8.0 database schema and installation playbook
- **Files:** `docs/DATABASE_SCHEMA.md`, `docs/INSTALLATION_AND_EXECUTION.md`, `README.md`
- **Commits:**
  - `C-L41`: `docs(db): write normalized MySQL schema documentation across all 20+ tables`
  - `C-L42`: `docs(setup): add installation, seeding, and verification execution guide`
