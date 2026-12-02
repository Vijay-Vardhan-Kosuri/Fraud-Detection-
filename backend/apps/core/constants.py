ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_INSTITUTION_ADMIN = "INSTITUTION_ADMIN"
ROLE_FRAUD_ANALYST = "FRAUD_ANALYST"
ROLE_INVESTIGATION_OFFICER = "FRAUD_INVESTIGATION_OFFICER"
ROLE_COMPLIANCE_OFFICER = "COMPLIANCE_OFFICER"
ROLE_AUDITOR = "AUDITOR"

ROLE_CHOICES = [
    (ROLE_SUPER_ADMIN, "Super Admin"),
    (ROLE_INSTITUTION_ADMIN, "Institution Administrator"),
    (ROLE_FRAUD_ANALYST, "Fraud Analyst"),
    (ROLE_INVESTIGATION_OFFICER, "Fraud Investigation Officer"),
    (ROLE_COMPLIANCE_OFFICER, "Compliance Officer"),
    (ROLE_AUDITOR, "Auditor / Read-Only"),
]

# Granular permission registry
PERMISSIONS = [
    # Platform & Settings
    ("platform.manage_settings", "Manage global system settings and data retention", "Platform"),
    ("platform.view_health", "Monitor application health and security events", "Platform"),
    # Institutions
    ("institutions.view", "View institution details", "Institutions"),
    ("institutions.manage", "Create, edit, and manage institutions", "Institutions"),
    # Users & Roles
    ("users.view", "View user accounts", "Users"),
    ("users.manage_all", "Create, edit, deactivate, delete any user", "Users"),
    ("users.manage_institution", "Manage employees and analysts within own institution", "Users"),
    ("roles.manage", "Manage roles and granular permissions", "Roles"),
    # Transactions
    ("transactions.view", "View transaction records", "Transactions"),
    ("transactions.import", "Import and validate transaction datasets", "Transactions"),
    ("customers.view", "View customer profiles and behavior analytics", "Transactions"),
    # Fraud Detection & Rules
    ("rules.view", "View fraud detection rules", "Detection"),
    ("rules.manage_global", "Manage global fraud detection rules and limits", "Detection"),
    ("rules.manage_institution", "Configure institution-specific rules within global limits", "Detection"),
    ("models.view", "View ML model analytics, metrics, and configurations", "Data Science"),
    ("models.configure", "Configure, train, activate, and deactivate ML models", "Data Science"),
    # Alerts
    ("alerts.view", "View fraud alerts", "Alerts"),
    ("alerts.triage", "Assign, escalate, comment, and mark alerts reviewed", "Alerts"),
    # Investigations
    ("investigations.view", "View investigation cases and timelines", "Investigations"),
    ("investigations.create", "Create and assign investigation cases", "Investigations"),
    ("investigations.work", "Add findings, notes, evidence, and update status/outcomes", "Investigations"),
    ("investigations.escalate", "Escalate cases to Compliance Officers", "Investigations"),
    # Compliance
    ("compliance.view", "View escalated cases and regulatory compliance records", "Compliance"),
    ("compliance.decide", "Approve/reject investigation outcomes and finalize regulatory reports", "Compliance"),
    # Reports & Exports
    ("reports.view", "View analytical dashboards and reports", "Reports"),
    ("reports.export", "Export reports in CSV, Excel, and PDF formats", "Reports"),
    # Audit & Notifications
    ("audit.view", "View audit logs and login/security activity", "Audit"),
    ("notifications.view", "View and manage notifications", "Notifications"),
    ("notifications.manage", "Send or configure system/institution notifications", "Notifications"),
]

ROLE_DEFAULT_PERMISSIONS = {
    ROLE_SUPER_ADMIN: [code for code, _, _ in PERMISSIONS],
    ROLE_INSTITUTION_ADMIN: [
        "institutions.view",
        "users.view",
        "users.manage_institution",
        "transactions.view",
        "transactions.import",
        "customers.view",
        "rules.view",
        "rules.manage_institution",
        "models.view",
        "alerts.view",
        "alerts.triage",
        "investigations.view",
        "investigations.create",
        "reports.view",
        "reports.export",
        "audit.view",
        "notifications.view",
        "notifications.manage",
    ],
    ROLE_FRAUD_ANALYST: [
        "transactions.view",
        "transactions.import",
        "customers.view",
        "rules.view",
        "models.view",
        "alerts.view",
        "alerts.triage",
        "investigations.view",
        "investigations.create",
        "investigations.work",
        "investigations.escalate",
        "reports.view",
        "notifications.view",
    ],
    ROLE_INVESTIGATION_OFFICER: [
        "transactions.view",
        "customers.view",
        "rules.view",
        "models.view",
        "alerts.view",
        "investigations.view",
        "investigations.work",
        "investigations.escalate",
        "reports.view",
        "notifications.view",
    ],
    ROLE_COMPLIANCE_OFFICER: [
        "transactions.view",
        "customers.view",
        "rules.view",
        "alerts.view",
        "investigations.view",
        "compliance.view",
        "compliance.decide",
        "reports.view",
        "reports.export",
        "audit.view",
        "notifications.view",
    ],
    ROLE_AUDITOR: [
        "institutions.view",
        "users.view",
        "transactions.view",
        "customers.view",
        "rules.view",
        "models.view",
        "alerts.view",
        "investigations.view",
        "compliance.view",
        "reports.view",
        "reports.export",
        "audit.view",
        "notifications.view",
    ],
}

# RBAC canonical registry: 6 enterprise roles mapped to 29 granular permissions
