# FraudGuard — Installation & Execution Guide

## Prerequisites
- **Python**: 3.11+ (verified on Python 3.14)
- **Node.js**: 20+ & npm
- **MySQL**: 8.0+ running on `127.0.0.1:3306`

## 1. Create MySQL Database
```sql
CREATE DATABASE fraudguard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 2. Backend Setup
```powershell
cd backend
cp .env.example .env
# Edit .env with your MySQL DB_USER and DB_PASSWORD
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_fraudguard
python manage.py runserver 0.0.0.0:8000
```

## 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## 4. Demonstration Accounts (Password: `FraudGuard@2026`)
| Role | Email | Institution |
|------|-------|-------------|
| Super Admin | `superadmin@fraudguard.io` | Platform Global |
| Institution Admin | `admin@apexbank.io` | Apex Horizon Bank |
| Institution Admin | `admin@finpulse.io` | FinPulse Payments |
| Fraud Analyst | `analyst@apexbank.io` | Apex Horizon Bank |
| Fraud Investigation Officer | `investigator@apexbank.io` | Apex Horizon Bank |
| Compliance Officer | `compliance@apexbank.io` | Apex Horizon Bank |
| Auditor (Read-Only) | `auditor@apexbank.io` | Apex Horizon Bank |

## 5. Automated End-to-End Tests
```powershell
cd backend
pytest
```

## Team Lead Execution Checklist
All 35 `lead/*` PRs targeting `main` and 42 commits verified.
