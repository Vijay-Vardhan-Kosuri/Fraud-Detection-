# Developer 3 (Frontend Engineer) — Pull Requests & Commits Plan
**Scope:** React + TypeScript + Tailwind CSS UI, Finch-Inspired Corporate Branding, Charts (Recharts), Lucide Icons, RBAC Navigation & Routing
**Branch Prefix:** `fe/*` | **Total:** **35 Pull Requests** & **42 Meaningful Commits**

---

## Sprint 1: Design System, Auth Flow & Shell Architecture (PR-F01 to PR-F09)

### `PR-F01` | Branch: `fe/core/vite-typescript-setup`
- **PR Title:** Initialize React 18, Vite 6, TypeScript, Tailwind CSS, Recharts, and Lucide dependencies
- **Files:** `frontend/package.json`, `frontend/tsconfig.json`, `frontend/postcss.config.js`
- **Commits:**
  - `C-F01`: `chore(fe): scaffold Vite + TypeScript + Tailwind + Recharts + Lucide React package configuration`

### `PR-F02` | Branch: `fe/core/finchinnovate-design-tokens`
- **PR Title:** Configure corporate RegTech color palette, Work Sans/Inter/JetBrains Mono fonts, and CSS base
- **Files:** `frontend/index.html`, `frontend/tailwind.config.js`, `frontend/src/index.css`
- **Commits:**
  - `C-F02`: `feat(ui): define cobalt #084AF3 / navy #012371 palette, typography, and tabular-nums utilities`

### `PR-F03` | Branch: `fe/core/vite-api-proxy`
- **PR Title:** Configure Vite dev server `/api` and `/media` reverse proxy to Django backend
- **Files:** `frontend/vite.config.ts`
- **Commits:**
  - `C-F03`: `chore(fe): configure strictPort Vite dev server with /api and /media proxy rules`

### `PR-F04` | Branch: `fe/core/typescript-domain-types`
- **PR Title:** Define TypeScript interfaces for Users, Roles, Institutions, Transactions, RiskAssessments, and Alerts
- **Files:** `frontend/src/types/index.ts`
- **Commits:**
  - `C-F04`: `feat(types): create strict TypeScript interfaces matching /api/v1/ backend contracts`

### `PR-F05` | Branch: `fe/core/axios-jwt-interceptor`
- **PR Title:** Build Axios API client with automatic JWT access/refresh queue and safe error formatter
- **Files:** `frontend/src/lib/api.ts`
- **Commits:**
  - `C-F05`: `feat(api-client): implement Axios JWT bearer injector, token refresh queue, and getErrorMessage`

### `PR-F06` | Branch: `fe/auth/auth-context-provider`
- **PR Title:** Implement AuthContext with login, logout, profile sync, and hasPermission/hasRole helpers
- **Files:** `frontend/src/context/AuthContext.tsx`
- **Commits:**
  - `C-F06`: `feat(auth): implement AuthProvider and permission evaluation hooks for 6 RBAC roles`

### `PR-F07` | Branch: `fe/ui/shared-enterprise-components`
- **PR Title:** Build RiskBadge, StatusPill, KpiCard, PageHeader, Modal, Pagination, and INR formatter
- **Files:** `frontend/src/components/UI.tsx`
- **Commits:**
  - `C-F07`: `feat(ui): build RiskBadge, StatusPill, KpiCard, Modal, Pagination, and formatINR helpers`
  - `C-F08`: `feat(ui): add LoadingState and EmptyState enterprise feedback components`

### `PR-F08` | Branch: `fe/layout/sidebar-and-notifications`
- **PR Title:** Create responsive sidebar navigation filtered by RBAC permissions and notification bell popover
- **Files:** `frontend/src/components/Layout.tsx`
- **Commits:**
  - `C-F09`: `feat(nav): build categorized enterprise sidebar with Lucide icons and SVG FraudGuard emblem`
  - `C-F10`: `feat(nav): add live unread notifications dropdown, mark-read actions, and synthetic demo badge`

### `PR-F09` | Branch: `fe/auth/login-reset-and-profile`
- **PR Title:** Build corporate LoginPage (with forgot/reset password & demo quick-fill) and ProfilePage
- **Files:** `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/ProfilePage.tsx`
- **Commits:**
  - `C-F11`: `feat(auth-ui): build split-screen LoginPage with forgot/reset password flow and 6-role quick-fill`
  - `C-F12`: `feat(profile): implement ProfilePage with password change form and effective permissions viewer`

---

## Sprint 2: Dashboards, Transactions, Import Mapper & Customer Analytics (PR-F10 to PR-F18)

### `PR-F10` | Branch: `fe/dashboard/super-admin-and-inst-admin`
- **PR Title:** Implement Executive Dashboard KPIs, trend AreaChart, and Risk Tier PieChart
- **Files:** `frontend/src/pages/DashboardPage.tsx`
- **Commits:**
  - `C-F13`: `feat(dashboard): build Super Admin and Institution Admin KPIs, trend charts, and institution tables`

### `PR-F11` | Branch: `fe/dashboard/analyst-officer-compliance-auditor`
- **PR Title:** Add tailored dashboard views for Fraud Analyst, Investigation Officer, Compliance, and Auditor
- **Files:** `frontend/src/pages/DashboardPage.tsx`
- **Commits:**
  - `C-F14`: `feat(dashboard): render role-specific operational queues and KPIs for Analyst, Officer, Compliance, Auditor`

### `PR-F12` | Branch: `fe/tx/transactions-table-and-filters`
- **PR Title:** Build TransactionsPage with multi-criteria filter bar and paginated ledger table
- **Files:** `frontend/src/pages/TransactionsPage.tsx`
- **Commits:**
  - `C-F15`: `feat(tx-ui): implement searchable transaction table with date, amount, location, and risk filters`

### `PR-F13` | Branch: `fe/tx/risk-explanation-and-live-modal`
- **PR Title:** Add Transaction Risk & SHAP Explanation modal and Live Transaction Scoring form
- **Files:** `frontend/src/pages/TransactionsPage.tsx`
- **Commits:**
  - `C-F16`: `feat(tx-ui): build explainable Risk Assessment modal with triggered rules and SHAP contributions`
  - `C-F17`: `feat(tx-ui): add live transaction simulation modal and rescore button`

### `PR-F14` | Branch: `fe/tx/dataset-import-preview`
- **PR Title:** Build ImportTransactionsPage with drag-and-select upload, missing-value alerts, and preview table
- **Files:** `frontend/src/pages/ImportTransactionsPage.tsx`
- **Commits:**
  - `C-F18`: `feat(import-ui): build CSV/Excel upload preview with missing-value detection and batch history`

### `PR-F15` | Branch: `fe/tx/column-mapper-and-templates`
- **PR Title:** Add configurable column mapping UI and CSV template / sample dataset downloads
- **Files:** `frontend/src/pages/ImportTransactionsPage.tsx`
- **Commits:**
  - `C-F19`: `feat(import-ui): implement interactive column mapping dropdowns and sample CSV downloads`

### `PR-F16` | Branch: `fe/customers/customer-directory`
- **PR Title:** Build Customer Profiles directory with search and risk tier badges
- **Files:** `frontend/src/pages/CustomersPage.tsx`
- **Commits:**
  - `C-F20`: `feat(customers): create searchable Customer Risk Profiles directory and baseline metrics cards`

### `PR-F17` | Branch: `fe/customers/behavior-analytics-charts`
- **PR Title:** Add daily/weekly/monthly spending BarCharts and location/payment distributions
- **Files:** `frontend/src/pages/CustomersPage.tsx`
- **Commits:**
  - `C-F21`: `feat(customers): render daily/weekly/monthly spending charts and unusual deviation list`

### `PR-F18` | Branch: `fe/monitoring/risk-analysis-page`
- **PR Title:** Build RiskAnalysisPage comparing Rule, Isolation Forest, RF, and XGBoost scores
- **Files:** `frontend/src/pages/RiskAnalysisPage.tsx`
- **Commits:**
  - `C-F22`: `feat(monitoring): build multi-detector comparison BarChart and 0-100 risk band guide`

---

## Sprint 3: Alerts, Rules, Investigations, Compliance & Data Science UI (PR-F19 to PR-F27)

### `PR-F19` | Branch: `fe/alerts/alert-center-table`
- **PR Title:** Build Fraud Alert Center with severity/status filtering and risk sorting
- **Files:** `frontend/src/pages/AlertsPage.tsx`
- **Commits:**
  - `C-F23`: `feat(alerts-ui): implement searchable, sortable Fraud Alert Center table`

### `PR-F20` | Branch: `fe/alerts/triage-and-case-creation`
- **PR Title:** Add Alert Triage modal supporting assignment, review comments, escalation, and case launch
- **Files:** `frontend/src/pages/AlertsPage.tsx`
- **Commits:**
  - `C-F24`: `feat(alerts-ui): add analyst triage modal with assign, mark reviewed, escalate, and case creation`

### `PR-F21` | Branch: `fe/rules/detection-rules-manager`
- **PR Title:** Build RulesPage for viewing, creating, toggling, and configuring detection rules
- **Files:** `frontend/src/pages/RulesPage.tsx`
- **Commits:**
  - `C-F25`: `feat(rules-ui): implement detection rules table with global limit display and rule editor modal`

### `PR-F22` | Branch: `fe/investigations/case-queue-and-views`
- **PR Title:** Build InvestigationsPage supporting All, Assigned, Escalated, and History views
- **Files:** `frontend/src/pages/InvestigationsPage.tsx`
- **Commits:**
  - `C-F26`: `feat(cases-ui): build investigation case list with deep-link support and officer assignment`

### `PR-F23` | Branch: `fe/investigations/notes-evidence-timeline`
- **PR Title:** Add investigation findings notes, evidence uploader, and audit timeline panel
- **Files:** `frontend/src/pages/InvestigationsPage.tsx`
- **Commits:**
  - `C-F27`: `feat(cases-ui): implement findings notes, file evidence attachment, and case timeline view`

### `PR-F24` | Branch: `fe/investigations/decision-and-escalation-ui`
- **PR Title:** Wire final investigation decision form and Compliance Officer escalation trigger
- **Files:** `frontend/src/pages/InvestigationsPage.tsx`
- **Commits:**
  - `C-F28`: `feat(cases-ui): add final investigation decision form and Compliance escalation button`

### `PR-F25` | Branch: `fe/compliance/compliance-reviews-ui`
- **PR Title:** Build CompliancePage for AML indicator inspection, SAR finalization, and compliance reports
- **Files:** `frontend/src/pages/CompliancePage.tsx`
- **Commits:**
  - `C-F29`: `feat(compliance-ui): implement AML review queue, regulatory decision modal, and finalized reports`

### `PR-F26` | Branch: `fe/ds/model-analytics-and-curves`
- **PR Title:** Build DataSciencePage Analytics tab with Train/Val/Test split selector, confusion matrix, ROC & PR curves
- **Files:** `frontend/src/pages/DataSciencePage.tsx`
- **Commits:**
  - `C-F30`: `feat(ds-ui): render Precision/Recall/F1/PR-AUC/ROC-AUC cards, confusion matrix, and ROC/PR LineCharts`
  - `C-F31`: `feat(ds-ui): add horizontal BarCharts for Feature Importance and SHAP mean impact`

### `PR-F27` | Branch: `fe/ds/comparison-config-and-history`
- **PR Title:** Add Model Comparison, Model Configuration weights editor, and Training History tabs
- **Files:** `frontend/src/pages/DataSciencePage.tsx`
- **Commits:**
  - `C-F32`: `feat(ds-ui): implement Model Comparison benchmark table, weight editor, and training run history`

---

## Sprint 4: Reporting, Administration, RBAC Routing & Build QA (PR-F28 to PR-F35)

### `PR-F28` | Branch: `fe/reports/analytics-and-export-center`
- **PR Title:** Build ReportsPage supporting 10 report types, date filtering, preview, and CSV/Excel/PDF downloads
- **Files:** `frontend/src/pages/ReportsPage.tsx`
- **Commits:**
  - `C-F33`: `feat(reports-ui): implement report selector, date filter, live preview, and blob file downloaders`

### `PR-F29` | Branch: `fe/admin/users-management-ui`
- **PR Title:** Build UsersPage with role-aware user provisioning modal and activation toggles
- **Files:** `frontend/src/pages/AdminPages.tsx`
- **Commits:**
  - `C-F34`: `feat(admin-ui): implement UsersPage provisioning form and account activation toggle`

### `PR-F30` | Branch: `fe/admin/roles-permission-matrix-ui`
- **PR Title:** Build interactive Role & Granular Permission Matrix editor
- **Files:** `frontend/src/pages/AdminPages.tsx`
- **Commits:**
  - `C-F35`: `feat(admin-ui): implement RolesPage permission checklist editor`

### `PR-F31` | Branch: `fe/admin/institutions-registry-ui`
- **PR Title:** Build InstitutionsPage displaying institution cards and onboarding modal
- **Files:** `frontend/src/pages/AdminPages.tsx`
- **Commits:**
  - `C-F36`: `feat(admin-ui): implement InstitutionsPage registry cards and creation modal`

### `PR-F32` | Branch: `fe/admin/audit-logs-and-settings-ui`
- **PR Title:** Build AuditLogsPage (audit trail + login security events) and SystemSettingsPage
- **Files:** `frontend/src/pages/AdminPages.tsx`
- **Commits:**
  - `C-F37`: `feat(admin-ui): implement paginated AuditLogsPage, LoginActivity tab, and SystemSettingsPage`

### `PR-F33` | Branch: `fe/routing/rbac-protected-routes`
- **PR Title:** Wire all application routes in App.tsx with ProtectedRoute RBAC enforcement
- **Files:** `frontend/src/App.tsx`, `frontend/src/main.tsx`
- **Commits:**
  - `C-F38`: `security(routing): wrap every route in ProtectedRoute with permission checks and Access Restricted view`
  - `C-F39`: `feat(routing): connect all 22 sidebar routes cleanly to page components`

### `PR-F34` | Branch: `fe/ui/responsive-and-error-states`
- **PR Title:** Polish responsive mobile drawer, table horizontal overflow, and inline API error banners
- **Files:** `frontend/src/components/Layout.tsx`, `frontend/src/pages/TransactionsPage.tsx`, `frontend/src/pages/AlertsPage.tsx`
- **Commits:**
  - `C-F40`: `fix(ui): refine mobile sidebar drawer, sticky header, and responsive table scroll containers`
  - `C-F41`: `fix(ui): standardize API error alert banners and loading states across pages`

### `PR-F35` | Branch: `fe/qa/production-typescript-build`
- **PR Title:** Verify zero TypeScript strict errors and clean Vite production bundle
- **Files:** `frontend/tsconfig.json`, `frontend/src/App.tsx`
- **Commits:**
  - `C-F42`: `chore(qa): validate tsc -b && vite build production bundle with zero type errors`
