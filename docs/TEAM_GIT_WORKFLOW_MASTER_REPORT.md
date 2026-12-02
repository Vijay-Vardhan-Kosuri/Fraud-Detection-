# FraudGuard — Team Git Workflow, Branch Isolation & 105-PR / 126-Commit Execution Plan

## 1. Executive Summary
This document defines the conflict-free Git branching, Pull Request (PR), and commit execution plan for the 3-person **FraudGuard** engineering team. Each developer works exclusively on independent feature branches scoped to non-overlapping file boundaries, producing **105 Pull Requests** and **126 meaningful commits** combined across four structured delivery sprints.

| Developer | Ownership Domain | Branch Prefix | Pull Requests | Meaningful Commits | Handoff Sheet |
|---|---|---|---:|---:|---|
| **Developer 1 (Team Lead)** | Database Schema, Authentication & RBAC Core, Data Science / ML Pipeline, Background Processing & Seeding | `lead/*` | 35 | 42 | [DEV1_TEAM_LEAD_PRS_AND_COMMITS.md](./DEV1_TEAM_LEAD_PRS_AND_COMMITS.md) |
| **Developer 2 (Backend)** | REST APIs, Serializers, Transaction Import Services, Investigations, Compliance, Analytics/Exports & E2E Tests | `be/*` | 35 | 42 | [DEV2_BACKEND_PRS_AND_COMMITS.md](./DEV2_BACKEND_PRS_AND_COMMITS.md) |
| **Developer 3 (Frontend)** | React + TypeScript UI, Tailwind Design System, Role Dashboards, Charts, Tables & Route Guards | `fe/*` | 35 | 42 | [DEV3_FRONTEND_PRS_AND_COMMITS.md](./DEV3_FRONTEND_PRS_AND_COMMITS.md) |
| **Combined Team Total** | **Full-Stack FraudGuard Enterprise Platform** | — | **105 PRs** | **126 Commits** | — |

---

## 2. Branching Model & Zero-Conflict Ownership Matrix

### Protected Branches
- `main`: Production-ready releases only; accepts merges exclusively from `develop` after full test verification.
- `develop`: Integration branch; accepts reviewed PRs from `lead/*`, `be/*`, and `fe/*`.

### Strict File Ownership Boundaries (No Cross-Branch File Collisions)
| Directory / File Scope | Owner | Notes |
|---|---|---|
| `backend/fraudguard_project/settings.py`, `__init__.py`, `backend/.env.example`, `backend/requirements.txt` | **Dev 1 (Lead)** | MySQL 8.0 PyMySQL, JWT, throttling, security middleware config |
| `backend/apps/*/models.py`, `backend/apps/*/migrations/*` | **Dev 1 (Lead)** | All normalized DB tables, indexes, constraints |
| `backend/apps/accounts/views.py` (Auth endpoints), `backend/apps/core/constants.py`, `permissions.py`, `middleware.py`, `management/commands/seed_fraudguard.py` | **Dev 1 (Lead)** | Login, lockout, reset token, RBAC registry, synthetic seeding |
| `backend/apps/detection/ml_engine.py`, `sample_data/**`, `docs/DATABASE_SCHEMA.md` | **Dev 1 (Lead)** | Rule engine, Isolation Forest, RF, XGBoost, SMOTE, SHAP, async hooks |
| `backend/apps/*/serializers.py`, `backend/apps/*/urls.py`, `backend/fraudguard_project/urls.py` | **Dev 2 (Backend)** | API routing & payload contracts |
| `backend/apps/institutions/views.py`, `transactions/views.py`, `transactions/services.py`, `detection/views.py`, `investigations/views.py`, `compliance/views.py`, `analytics/**`, `audit/**`, `notifications/**` | **Dev 2 (Backend)** | Business endpoints, CSV/Excel validation, PDF/Excel/CSV reports |
| `backend/tests/**`, `docs/API_DOCUMENTATION.md` | **Dev 2 (Backend)** | Automated E2E + RBAC negative tests & API reference |
| `frontend/**` | **Dev 3 (Frontend)** | Completely isolated React + Vite + TypeScript + Tailwind workspace |

---

## 3. Git Rules & Commit Hygiene
1. **Always branch from latest `develop`:**
   ```bash
   git checkout develop && git pull origin develop
   git checkout -b <prefix>/<module>/<topic>
   ```
2. **Never edit files outside your ownership boundary.** If an API contract field changes, Dev 2 updates the serializer + `docs/API_DOCUMENTATION.md`, and Dev 3 updates `frontend/src/types/index.ts` in a separate `fe/*` PR.
3. **Commit Format (Conventional Commits):**
   `<type>(<scope>): <imperative summary>`
   Types used: `feat`, `fix`, `security`, `perf`, `refactor`, `test`, `docs`.
4. **PR Merge Rules:**
   - Every PR targets `develop` (never directly to `main`).
   - Minimum 1 peer approval (Lead reviews `be/*` and `fe/*`; Backend reviews `lead/*`).
   - Squash or rebase-merge disabled only when preserving multi-commit atomic history (`--no-ff` recommended so all 126 commits remain visible in Git history!).

---

## 4. Sprint Merge Sequencing (4 Sprints)
- **Sprint 1 (Foundation — PRs 1–9 per dev, 27 PRs total):** Project setup, MySQL 8.0 schemas, JWT auth, base API routing, Tailwind/Finch-inspired design tokens, and `AuthContext`.
- **Sprint 2 (Core Monitoring — PRs 10–18 per dev, 27 PRs total):** Customer & Transaction schemas, Rule Engine, CSV/Excel ingestion service, Alert triage APIs, Transactions/Import/Alerts UI.
- **Sprint 3 (ML & Case Workflows — PRs 19–27 per dev, 27 PRs total):** Isolation Forest, Random Forest, XGBoost, SMOTE/SHAP, Investigations & Compliance workflows, Data Science Lab & Case Management UI.
- **Sprint 4 (Reporting, Security, Testing & Hardening — PRs 28–35 per dev, 24 PRs total):** Async/background processing, audit/login monitoring, CSV/Excel/PDF exports, RBAC negative tests, role dashboards polish, and documentation.
