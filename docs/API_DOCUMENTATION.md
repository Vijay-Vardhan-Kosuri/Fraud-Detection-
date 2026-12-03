# FraudGuard — REST API Documentation (`/api/v1/`)

Authentication uses JWT Bearer tokens (`Authorization: Bearer <access_token>`). All endpoints enforce backend RBAC permissions and strict institution isolation.

## Authentication & RBAC (`/api/v1/auth/`)
- `POST /login/` — Authenticates user, enforces lockout policy, records `LoginActivity` & `AuditLog`, returns JWT + effective permissions.
- `POST /logout/` — Blacklists refresh token & logs event.
- `POST /token/refresh/` — Rotates JWT access/refresh pair.
- `GET, PATCH /me/` — Retrieve or update own profile.
- `POST /change-password/` — Update password after verifying current password.
- `POST /forgot-password/`, `POST /reset-password/` — Hashed token password reset flow.
- `GET, POST, PATCH /users/`, `POST /users/{id}/toggle_active/` — Provision and manage users within RBAC scope.
- `GET, POST /roles/`, `POST /roles/{id}/update_permissions/` — Manage granular role permissions (`SUPER_ADMIN`).
- `GET /permissions/`, `GET /login-history/`, `GET /permission-history/`

## Institutions (`/api/v1/institutions/`)
- `GET, POST, PATCH /` — Manage registered banks/fintechs (`SUPER_ADMIN` full; `INSTITUTION_ADMIN` own institution thresholds).

## Transactions & Customers (`/api/v1/transactions/`)
- `GET, POST /records/` — Search/filter transactions or record & score a live transaction.
- `POST /records/preview_import/` — Parse CSV/Excel upload, inspect missing values & suggest column mapping.
- `POST /records/import_dataset/` — Validate, deduplicate, import, score, and update customer baselines.
- `POST /records/{id}/rescore/` — Re-run Fraud Detection Engine on transaction.
- `GET /records/download_template/`, `GET /records/download_sample_csv/`
- `GET /imports/` — List historical dataset import batches.
- `GET /customers/`, `GET /customers/{id}/behavior_analytics/` — Customer profiles & daily/weekly/monthly spending analytics.

## Fraud Detection & Data Science (`/api/v1/detection/`)
- `GET, POST, PATCH, DELETE /rules/` — Configurable behavioral rules bounded by global limits.
- `GET /alerts/`, `POST /alerts/{id}/assign/`, `mark_reviewed/`, `add_comment/`, `escalate/`, `create_investigation/`
- `GET, PATCH /model-configs/`, `POST /model-configs/{id}/toggle_active/`
- `GET /models/summary/`, `GET /models/training_runs/`, `POST /models/train/`

## Investigations & Compliance
- `GET, POST, PATCH /api/v1/investigations/cases/`
- `POST /api/v1/investigations/cases/{id}/{assign,update_status,add_note,upload_evidence,escalate,submit_decision}/`
- `GET /api/v1/compliance/reviews/`, `POST /api/v1/compliance/reviews/{id}/submit_decision/`

## Analytics, Reports, Audit & Notifications
- `GET /api/v1/analytics/dashboard/` — Role-tailored live KPIs & chart series.
- `GET /api/v1/analytics/reports/summary/`, `POST /api/v1/analytics/reports/export/` (CSV / Excel / PDF)
- `GET /api/v1/analytics/system-health/`, `GET, PATCH /api/v1/analytics/system-settings/`
- `GET /api/v1/audit/logs/` — Read-only immutable audit log stream.
- `GET /api/v1/notifications/`, `GET /unread_count/`, `POST /{id}/mark_read/`, `POST /mark_all_read/`

## Backend Verification
All 35 backend PRs (`be/*`) and 42 commits verified against DRF + Django test runner.
